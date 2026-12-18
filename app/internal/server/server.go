// Package server exposes the generator to the embedded web UI (docs/app-design.md section 9). The UI only uses the small JSON API below, so the
// same page can later be served by a native-window shell or an in-process WASM backend.
package server

import (
	"archive/zip"
	"bytes"
	"embed"
	"encoding/base64"
	"encoding/json"
	"fmt"
	"io/fs"
	"net"
	"net/http"
	"os"
	"os/exec"
	"path"
	"path/filepath"
	"regexp"
	"runtime"
	"strings"
	"sync"
	"sync/atomic"
	"time"

	"s2mapgen/internal/gen"
)

//go:embed web
var webFS embed.FS

// Version, Commit and BuildDate are set at build time with -ldflags "-X s2mapgen/internal/server.Version=..." (see build.sh and the release workflow).
var (
	Version   = "0.1.0-dev"
	Commit    = "unknown"
	BuildDate = "unknown"
)

// RepoURL and Credit are shown in the About box of the UI and by --version.
const (
	RepoURL = "https://github.com/kasperbrandenburg/settlers2-10th-mapgenerator"
	Credit  = "Kasper Brandenburg"
)

// Server holds the shutdown hooks and the heartbeat state.
type Server struct {
	// LAN is true when the server listens beyond loopback (opt-in, trusted home networks only): remote clients may generate and download, nothing else.
	LAN bool
	// Debug prints an access log line per request (--debug); Log receives the lines (default: the console).
	Debug    bool
	Log      func(string)
	lastPing atomic.Int64
	pinged   atomic.Bool
	quit     chan struct{}
	once     sync.Once
}

// New creates a server; Quit() is closed when the user presses Quit or the page has been gone for too long.
func New() *Server {
	s := &Server{quit: make(chan struct{})}
	s.lastPing.Store(time.Now().UnixNano())
	return s
}

// Done is closed when the process should exit.
func (s *Server) Done() <-chan struct{} { return s.quit }

func (s *Server) shutdown() { s.once.Do(func() { close(s.quit) }) }

// WatchIdle ends the process when the page has pinged at least once and then stayed silent for `idle` (page closed), or never connected for 10x.
func (s *Server) WatchIdle(idle time.Duration) {
	go func() {
		for {
			select {
			case <-s.quit:
				return
			case <-time.After(2 * time.Second):
			}
			since := time.Since(time.Unix(0, s.lastPing.Load()))
			if (s.pinged.Load() && since > idle) || (!s.pinged.Load() && since > 10*idle) {
				s.shutdown()
				return
			}
		}
	}()
}

var iconTypes = map[string]string{".png": "image/png", ".svg": "image/svg+xml"}

// indexPage is index.html with the logo and the favicons inlined as data: URIs (from the embedded icon files), so that showing them never depends
// on a second HTTP request (issue #23: a Windows browser showed a broken logo). The icon files stay available at their own URLs as well.
func indexPage() []byte {
	b, _ := webFS.ReadFile("web/index.html")
	uri := func(typ, file string) string {
		d, _ := webFS.ReadFile("web/" + file)
		return "data:" + typ + ";base64," + base64.StdEncoding.EncodeToString(d)
	}
	return []byte(strings.NewReplacer("%%LOGO_PNG%%", uri("image/png", "logo-64.png"), "%%FAVICON_PNG%%", uri("image/png", "favicon-32.png"),
		"%%FAVICON_SVG%%", uri("image/svg+xml", "favicon.svg")).Replace(string(b)))
}

// Handler returns the HTTP handler.
func (s *Server) Handler() http.Handler {
	mux := http.NewServeMux()
	sub, _ := fs.Sub(webFS, "web")
	files := http.FileServer(http.FS(sub))
	index := indexPage()
	mux.HandleFunc("/", func(w http.ResponseWriter, r *http.Request) {
		switch r.URL.Path {
		case "/":
			w.Header().Set("Cache-Control", "no-store")
			w.Header().Set("Content-Type", "text/html; charset=utf-8")
			_, _ = w.Write(index)
			return
		case "/index.html":
			w.Header().Set("Cache-Control", "no-store")
		case "/favicon.svg", "/favicon-32.png", "/logo-64.png": // the app's icon (assets/icons, tools/icons/make_icons.py)
			w.Header().Set("Cache-Control", "public, max-age=3600")
			// explicit: the standard library would ask the operating system's MIME registry on Windows
			w.Header().Set("Content-Type", iconTypes[path.Ext(r.URL.Path)])
		default:
			s.errorPage(w, 404, "That page does not exist.", "Go back to the generator")
			return
		}
		files.ServeHTTP(w, r)
	})
	mux.HandleFunc("/debug/assets", s.localOnlyHandler(func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "text/html; charset=utf-8")
		w.Header().Set("Cache-Control", "no-store")
		_, _ = w.Write([]byte(selfTestPage))
	}))
	mux.HandleFunc("/api/imgfail", s.localOnlyHandler(s.browserReport))
	mux.HandleFunc("/api/diag", s.localOnlyHandler(s.diag))
	mux.HandleFunc("/api/ping", s.ping)
	mux.HandleFunc("/api/info", s.info)
	mux.HandleFunc("/api/generate", s.generate)
	mux.HandleFunc("/api/nextfair", s.nextFair)
	mux.HandleFunc("/api/download", s.download)
	mux.HandleFunc("/api/export", s.localOnlyHandler(s.export))
	mux.HandleFunc("/api/checkdir", s.localOnlyHandler(s.checkDir))
	mux.HandleFunc("/api/openfolder", s.localOnlyHandler(s.openFolder))
	mux.HandleFunc("/api/quit", s.localOnlyHandler(func(w http.ResponseWriter, r *http.Request) {
		writeJSON(w, map[string]bool{"ok": true})
		go func() { time.Sleep(200 * time.Millisecond); s.shutdown() }()
	}))
	return s.accessLog(s.guard(mux))
}

func isLoopbackAddr(remote string) bool {
	h, _, err := net.SplitHostPort(remote)
	if err != nil {
		return false
	}
	ip := net.ParseIP(h)
	return ip != nil && ip.IsLoopback()
}

// privateAddr reports whether a remote address is loopback, link-local or in 10/8, 172.16/12, 192.168/16 (or the IPv6 equivalents).
func privateAddr(remote string) bool {
	h, _, err := net.SplitHostPort(remote)
	if err != nil {
		return false
	}
	ip := net.ParseIP(h)
	return ip != nil && (ip.IsLoopback() || ip.IsPrivate() || ip.IsLinkLocalUnicast())
}

func hostOnly(h string) string {
	if strings.HasPrefix(h, "[") {
		if i := strings.Index(h, "]"); i > 0 {
			return h[1:i]
		}
	}
	if i := strings.LastIndex(h, ":"); i >= 0 {
		return h[:i]
	}
	return h
}

// hostAllowed: loopback names always; in LAN mode additionally private IP literals and the machine's own host name (DNS-rebinding protection: a
// public name resolving to a private address is not accepted).
func (s *Server) hostAllowed(host string) bool {
	h := hostOnly(host)
	if h == "127.0.0.1" || h == "localhost" || h == "::1" {
		return true
	}
	if !s.LAN {
		return false
	}
	if ip := net.ParseIP(h); ip != nil {
		return ip.IsPrivate() || ip.IsLinkLocalUnicast() || ip.IsLoopback()
	}
	name, _ := os.Hostname()
	name = strings.ToLower(name)
	h = strings.ToLower(h)
	return h == name || h == strings.TrimSuffix(name, ".local")+".local"
}

// guard enforces: peers must be loopback (or, in LAN mode, private/link-local); the Host header must be an allowed name; browser POSTs must be same-origin.
func (s *Server) guard(h http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if !(isLoopbackAddr(r.RemoteAddr) || (s.LAN && privateAddr(r.RemoteAddr))) {
			http.Error(w, "forbidden", http.StatusForbidden)
			return
		}
		if !s.hostAllowed(r.Host) {
			http.Error(w, "forbidden", http.StatusForbidden)
			return
		}
		if r.Method == http.MethodPost {
			if o := r.Header.Get("Origin"); o != "" {
				if i := strings.Index(o, "://"); i < 0 || !strings.EqualFold(o[i+3:], r.Host) {
					http.Error(w, "forbidden", http.StatusForbidden)
					return
				}
			}
		}
		h.ServeHTTP(w, r)
	})
}

// localOnlyHandler restricts an endpoint to loopback clients (anything that touches the host machine: export to a folder, open folder, quit).
func (s *Server) localOnlyHandler(f http.HandlerFunc) http.HandlerFunc {
	return func(w http.ResponseWriter, r *http.Request) {
		if !isLoopbackAddr(r.RemoteAddr) {
			fail(w, 403, "This action is only available on the computer that runs the generator. Use \"Download map\" instead.")
			return
		}
		f(w, r)
	}
}

// download returns a zip of the .s2m, the preview .bmp and the fairness report; nothing is written on the host and the zip entries are fixed names.
func (s *Server) download(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodPost {
		fail(w, 405, "Use the Download button.")
		return
	}
	cfg, ok := decodeConfig(w, r)
	if !ok {
		return
	}
	cfg.Name = badName.ReplaceAllString(cfg.Name, "_")
	if len(cfg.Name) > 60 {
		cfg.Name = cfg.Name[:60]
	}
	res, err := gen.Generate(cfg)
	if err != nil {
		fail(w, 400, friendly(err))
		return
	}
	if !res.Report.Fair {
		fail(w, 409, "This map is not fair for every player ("+strings.Join(res.Report.Problems, "; ")+"). Pick another seed or use \"Find a fair seed\".")
		return
	}
	s2m, bmp := res.Files()
	rep, _ := json.MarshalIndent(map[string]interface{}{"config": res.Cfg, "algo": gen.Algo, "fairness": res.Report}, "", " ")
	var buf bytes.Buffer
	zw := zip.NewWriter(&buf)
	for _, f := range []struct {
		n string
		d []byte
	}{{res.Cfg.Name + ".s2m", s2m}, {res.Cfg.Name + ".bmp", bmp}, {res.Cfg.Name + "_fairness.json", append(rep, '\n')}} {
		fw, err := zw.Create(f.n)
		if err == nil {
			_, err = fw.Write(f.d)
		}
		if err != nil {
			fail(w, 500, "Could not create the download.")
			return
		}
	}
	if err := zw.Close(); err != nil {
		fail(w, 500, "Could not create the download.")
		return
	}
	w.Header().Set("Content-Type", "application/zip")
	w.Header().Set("Content-Disposition", `attachment; filename="`+res.Cfg.Name+`.zip"`)
	w.Header().Set("Content-Length", fmt.Sprint(buf.Len()))
	_, _ = w.Write(buf.Bytes())
}

func (s *Server) errorPage(w http.ResponseWriter, code int, msg, link string) {
	w.Header().Set("Content-Type", "text/html; charset=utf-8")
	w.WriteHeader(code)
	fmt.Fprintf(w, `<!doctype html><meta charset=utf-8><title>Settlers II Map Generator</title><body style="font:16px sans-serif;max-width:32em;margin:4em auto"><h1>Oops</h1><p>%s</p><p><a href="/">%s</a></p>`, msg, link)
}

func writeJSON(w http.ResponseWriter, v interface{}) {
	w.Header().Set("Content-Type", "application/json")
	_ = json.NewEncoder(w).Encode(v)
}

func fail(w http.ResponseWriter, code int, msg string) {
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(code)
	_ = json.NewEncoder(w).Encode(map[string]string{"error": msg})
}

func (s *Server) ping(w http.ResponseWriter, r *http.Request) {
	s.lastPing.Store(time.Now().UnixNano())
	s.pinged.Store(true)
	writeJSON(w, map[string]string{"app": "s2mapgen", "version": Version})
}

func (s *Server) info(w http.ResponseWriter, r *http.Request) {
	remote := !isLoopbackAddr(r.RemoteAddr)
	type fam struct {
		Key          string `json:"key"`
		Label        string `json:"label"`
		Experimental bool   `json:"experimental"`
	}
	var fams []fam
	for _, f := range gen.Families {
		fams = append(fams, fam{f.Key, f.Label, f.Experimental})
	}
	exportDir, defaultDir := ExportDir(), DefaultExportDir()
	if remote {
		exportDir, defaultDir = "", "" // do not reveal the host's paths to remote clients
	}
	writeJSON(w, map[string]interface{}{"version": Version, "commit": Commit, "buildDate": BuildDate, "repo": RepoURL, "credit": Credit, "algo": gen.Algo, "sliders": gen.Sliders, "presets": gen.Presets, "layouts": gen.Layouts, "tolerances": gen.Tolerances, "access": gen.AccessModel(), "families": fams,
		"exportDir": exportDir, "defaultExportDir": defaultDir, "remote": remote, "lan": s.LAN, "sizes": []int{81, 101, 125, 151, 175, 201, 255}, "players": []int{2, 3, 4, 5, 6}, "minSize": gen.MinSize, "seaMinSize": gen.SeaMinSize, "os": runtime.GOOS})
}

type previewJSON struct {
	W        int      `json:"w"`
	Terrain  string   `json:"terrain"` // per node: 0 water 1 sand 2 meadow 3 rock 4 snow 5 other buildable
	Height   string   `json:"height"`  // int16 LE per node, divided by 8
	Trees    string   `json:"trees"`   // 0/1
	Stones   string   `json:"stones"`  // 0/1
	Animals  string   `json:"animals"` // 0 none 1 deer 2 rabbit
	Goods    string   `json:"goods"`   // 0 none 1 coal 2 iron 3 gold 4 stone 5 fish
	Sites    string   `json:"sites"`   // 0 none 1 flag 2 small 3 medium 4 large
	Starts   [][2]int `json:"starts"`
	Harbors  [][3]int `json:"harbors"` // harbour spots: x, y, 0 home / 1 island
	Radius   int      `json:"radius"`
	Thumb    string   `json:"thumb"`    // 128x128 RGB of the skirmish-menu thumbnail
	Base     string   `json:"base"`     // per node RGB of the thumbnail model (no trees, no resources), the large preview samples it at its own resolution
	TreeKind string   `json:"treekind"` // per node 0 none 1 fir 2 broadleaf 3 birch
}

func b64(b []byte) string { return base64.StdEncoding.EncodeToString(b) }

func preview(r *gen.Result) previewJSON {
	g := r.G
	n := g.N
	ter, tr, st, go_, si := make([]byte, n), make([]byte, n), make([]byte, n), make([]byte, n), make([]byte, n)
	h := make([]byte, 2*n)
	an := make([]byte, n)
	for _, a := range r.Animals {
		an[a.Y*g.W+a.X] = 1
		if a.Type == 0x4A9BEF83 {
			an[a.Y*g.W+a.X] = 2
		}
	}
	for i := 0; i < n; i++ {
		switch {
		case r.Water[i]:
			ter[i] = 0
		default:
			switch gen.PatternClassOf(r.Pat[i]) {
			case "Sand":
				ter[i] = 1
			case "Meadow":
				ter[i] = 2
			case "Rock":
				ter[i] = 3
			case "Snow":
				ter[i] = 4
			default:
				ter[i] = 5
			}
		}
		z := gen.NodeHeight(r, i) / 8
		h[2*i], h[2*i+1] = byte(z), byte(z>>8)
		if _, ok := r.Trees[i]; ok {
			tr[i] = 1
		}
		if _, ok := r.Stones[i]; ok {
			st[i] = 1
		}
		if t, ok := r.Res[i]; ok {
			go_[i] = gen.GoodCode(t)
		}
		si[i] = byte(r.Sites[i])
	}
	var starts [][2]int
	for _, s := range g.Starts {
		starts = append(starts, [2]int{s.X(), s.Y()})
	}
	var harbors [][3]int
	for _, h := range r.Harbors {
		k := 0
		if h.Kind == "island" {
			k = 1
		}
		harbors = append(harbors, [3]int{h.X, h.Y, k})
	}
	px := r.PreviewPixels()
	th := make([]byte, 0, 3*len(px))
	for _, p := range px {
		th = append(th, p[2], p[1], p[0])
	}
	base, tk := r.PreviewBase()
	return previewJSON{Base: b64(base), TreeKind: b64(tk), Thumb: b64(th), W: g.W, Terrain: b64(ter), Height: b64(h), Trees: b64(tr), Stones: b64(st), Animals: b64(an), Goods: b64(go_), Sites: b64(si), Starts: starts, Harbors: harbors, Radius: r.Report.Radius}
}

func stats(r *gen.Result) map[string]int {
	water, hi, lo := 0, -1<<30, 1<<30
	for _, w := range r.Water {
		if w {
			water++
		}
	}
	for _, v := range r.Elev {
		hi, lo = max(hi, int(v)), min(lo, int(v))
	}
	cnt := map[int8]int{}
	for _, v := range r.Sites {
		cnt[v]++
	}
	goods := map[uint32]int{}
	for _, t := range r.Res {
		goods[t]++
	}
	return map[string]int{"water": water, "large": cnt[gen.SiteLarge], "medium": cnt[gen.SiteMedium], "small": cnt[gen.SiteSmall], "trees": len(r.Trees),
		"stones": len(r.Stones), "animals": len(r.Animals), "doodads": len(r.Doodads), "coal": goods[gen.GoodCoal], "iron": goods[gen.GoodIron], "gold": goods[gen.GoodGold],
		"stone": goods[gen.GoodStone], "fish": goods[gen.GoodFish], "heightMin": lo, "heightMax": hi, "continents": len(r.Recs)}
}

func decodeConfig(w http.ResponseWriter, r *http.Request) (gen.Config, bool) {
	var cfg gen.Config
	r.Body = http.MaxBytesReader(w, r.Body, 1<<16)
	if err := json.NewDecoder(r.Body).Decode(&cfg); err != nil {
		fail(w, 400, "The settings could not be read.")
		return cfg, false
	}
	return cfg, true
}

func friendly(err error) string {
	return "These settings cannot be used: " + err.Error() + "."
}

func (s *Server) generate(w http.ResponseWriter, r *http.Request) {
	cfg, ok := decodeConfig(w, r)
	if !ok {
		return
	}
	t := time.Now()
	res, err := gen.Generate(cfg)
	if err != nil {
		fail(w, 400, friendly(err))
		return
	}
	writeJSON(w, map[string]interface{}{"config": res.Cfg, "preview": preview(res), "fairness": res.Report, "stats": stats(res), "ms": time.Since(t).Milliseconds()})
}

// nextFair looks for the next seeds (at most 40) whose map passes the fairness check; used by the "find a fair seed" button.
func (s *Server) nextFair(w http.ResponseWriter, r *http.Request) {
	cfg, ok := decodeConfig(w, r)
	if !ok {
		return
	}
	deadline := time.Now().Add(25 * time.Second)
	for k := 1; k <= 40 && time.Now().Before(deadline); k++ {
		c := cfg
		c.Seed = cfg.Seed + uint32(k)
		c.Name = ""
		res, err := gen.Generate(c)
		if err != nil {
			fail(w, 400, friendly(err))
			return
		}
		if res.Report.Fair {
			writeJSON(w, map[string]uint32{"seed": c.Seed})
			return
		}
	}
	fail(w, 404, "No fair map was found in the next 40 seeds. Try different settings.")
}

var badName = regexp.MustCompile(`[^A-Za-z0-9_\-]`)

type exportReq struct {
	Config gen.Config `json:"config"`
	Dir    string     `json:"dir"`
}

func (s *Server) export(w http.ResponseWriter, r *http.Request) {
	var req exportReq
	r.Body = http.MaxBytesReader(w, r.Body, 1<<16)
	if err := json.NewDecoder(r.Body).Decode(&req); err != nil {
		fail(w, 400, "The export request could not be read.")
		return
	}
	req.Config.Name = badName.ReplaceAllString(req.Config.Name, "_")
	if len(req.Config.Name) > 60 {
		req.Config.Name = req.Config.Name[:60]
	}
	res, err := gen.Generate(req.Config)
	if err != nil {
		fail(w, 400, friendly(err))
		return
	}
	if !res.Report.Fair {
		fail(w, 409, "This map is not fair for every player ("+strings.Join(res.Report.Problems, "; ")+"). Pick another seed or use \"Find a fair seed\".")
		return
	}
	env := SystemEnv()
	dir := ExpandDir(env, req.Dir)
	if dir == "" {
		dir = ExportDir()
	}
	dir = filepath.Clean(dir)
	if !filepath.IsAbs(dir) {
		fail(w, 400, "Please enter the full path of the folder (for example "+exampleDir(env)+"), or use \"Download map (.zip)\".")
		return
	}
	if err := os.MkdirAll(dir, 0o755); err != nil {
		fail(w, 500, "Could not create the folder "+dir+": "+Reason(err)+". "+Hint(env.GOOS))
		return
	}
	s2m, bmp := res.Files()
	rep, _ := json.MarshalIndent(map[string]interface{}{"config": res.Cfg, "algo": gen.Algo, "fairness": res.Report}, "", " ")
	files := map[string][]byte{res.Cfg.Name + ".s2m": s2m, res.Cfg.Name + ".bmp": bmp, res.Cfg.Name + "_fairness.json": append(rep, '\n')}
	for _, name := range []string{res.Cfg.Name + ".s2m", res.Cfg.Name + ".bmp", res.Cfg.Name + "_fairness.json"} {
		if err := os.WriteFile(filepath.Join(dir, name), files[name], 0o644); err != nil {
			fail(w, 500, "Could not write "+filepath.Join(dir, name)+": "+Reason(err)+". "+Hint(env.GOOS))
			return
		}
	}
	saveSettings(settings{ExportDir: dir})
	writeJSON(w, map[string]interface{}{"dir": dir, "files": []string{res.Cfg.Name + ".s2m", res.Cfg.Name + ".bmp", res.Cfg.Name + "_fairness.json"}})
}

func exampleDir(e Env) string {
	if e.GOOS == "windows" {
		return `C:\Users\<you>\Documents\S2\maps`
	}
	return "/home/<you>/Documents/S2/maps"
}

// checkDir tells the UI whether a folder can be written to, without creating it or leaving a file behind.
func (s *Server) checkDir(w http.ResponseWriter, r *http.Request) {
	var req struct {
		Dir string `json:"dir"`
	}
	if err := json.NewDecoder(http.MaxBytesReader(w, r.Body, 1<<16)).Decode(&req); err != nil {
		fail(w, 400, "The request could not be read.")
		return
	}
	env := SystemEnv()
	dir := ExpandDir(env, req.Dir)
	if dir == "" {
		dir = ExportDir()
	}
	dir = filepath.Clean(dir)
	out := map[string]interface{}{"dir": dir, "ok": true, "exists": env.IsDir(dir)}
	if !filepath.IsAbs(dir) {
		out["ok"], out["error"] = false, "Enter the full path of the folder, for example "+exampleDir(env)+"."
	} else if err := CheckWritable(dir); err != nil {
		out["ok"], out["error"], out["hint"] = false, "Cannot write to "+dir+": "+Reason(err)+".", Hint(env.GOOS)
	}
	writeJSON(w, out)
}

func (s *Server) openFolder(w http.ResponseWriter, r *http.Request) {
	var req struct {
		Dir string `json:"dir"`
	}
	if err := json.NewDecoder(http.MaxBytesReader(w, r.Body, 1<<16)).Decode(&req); err != nil || req.Dir == "" {
		fail(w, 400, "No folder given.")
		return
	}
	if st, err := os.Stat(req.Dir); err != nil || !st.IsDir() {
		fail(w, 404, "That folder does not exist.")
		return
	}
	OpenURL(req.Dir)
	writeJSON(w, map[string]bool{"ok": true})
}

// OpenURL opens a URL or folder with the system's default handler.
func OpenURL(target string) {
	var cmd *exec.Cmd
	switch runtime.GOOS {
	case "windows":
		cmd = exec.Command("rundll32", "url.dll,FileProtocolHandler", target)
	case "darwin":
		cmd = exec.Command("open", target)
	default:
		cmd = exec.Command("xdg-open", target)
	}
	_ = cmd.Start()
}

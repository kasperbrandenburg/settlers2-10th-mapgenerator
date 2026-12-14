package server

import (
	"fmt"
	"io"
	"mime"
	"net/http"
	"os"
	"runtime"
	"strings"
	"sync"
	"time"
)

// Diagnostics for "the page looks broken" reports (issue #23): an access log (--debug), a local-only self-test page that fetches every asset the
// way the browser does and shows the result, and an endpoint where the page reports an image that failed to load; reports are printed to the
// console of the program so that a user can copy them.

// logWriter records what a handler wrote.
type logWriter struct {
	http.ResponseWriter
	status int
	bytes  int
}

func (l *logWriter) WriteHeader(code int) { l.status = code; l.ResponseWriter.WriteHeader(code) }
func (l *logWriter) Write(b []byte) (int, error) {
	if l.status == 0 {
		l.status = 200
	}
	n, err := l.ResponseWriter.Write(b)
	l.bytes += n
	return n, err
}

func (s *Server) logf(format string, a ...interface{}) {
	if s.Log != nil {
		s.Log(fmt.Sprintf(format, a...))
		return
	}
	fmt.Println(fmt.Sprintf(format, a...))
}

// accessLog prints one line per request when Debug is set: method, path, status, content type, bytes and the headers that matter for images.
func (s *Server) accessLog(h http.Handler) http.Handler {
	if !s.Debug {
		return h
	}
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path == "/api/ping" {
			h.ServeHTTP(w, r)
			return
		}
		lw := &logWriter{ResponseWriter: w}
		h.ServeHTTP(lw, r)
		if lw.status == 0 {
			lw.status = 200
		}
		s.logf("%s %s %s -> %d %s %d bytes | host=%s ua=%q sec-fetch-dest=%q sec-fetch-site=%q referer=%q", time.Now().Format("15:04:05"), r.Method, r.URL.RequestURI(),
			lw.status, lw.Header().Get("Content-Type"), lw.bytes, r.Host, r.UserAgent(), r.Header.Get("Sec-Fetch-Dest"), r.Header.Get("Sec-Fetch-Site"), r.Referer())
	})
}

var reported sync.Map

// browserReport prints what the page reports (an image that failed to load, or the result of the self-test page).
func (s *Server) browserReport(w http.ResponseWriter, r *http.Request) {
	b, _ := io.ReadAll(http.MaxBytesReader(w, r.Body, 1<<16))
	msg := strings.TrimSpace(string(b))
	if len(msg) > 4000 {
		msg = msg[:4000]
	}
	// a failure is printed once per kind; a self-test report each time
	key := msg
	if i := strings.Index(msg, "|"); i > 0 {
		key = msg[:i]
	}
	if _, dup := reported.LoadOrStore(key, true); dup && !strings.HasPrefix(msg, "self-test") {
		w.WriteHeader(204)
		return
	}
	msg = strings.ReplaceAll(msg, " // ", "\n  ")
	s.logf("[browser report] %s\n  from: ua=%q sec-fetch-dest=%q sec-fetch-site=%q referer=%q", msg, r.UserAgent(), r.Header.Get("Sec-Fetch-Dest"), r.Header.Get("Sec-Fetch-Site"), r.Referer())
	w.WriteHeader(204)
}

// Diag describes the environment for bug reports: build, operating system, what the standard library thinks the MIME types of our assets are
// (on Windows it asks the registry), where the program runs from.
func Diag() map[string]string {
	exe, _ := os.Executable()
	wd, _ := os.Getwd()
	return map[string]string{"version": Version, "commit": Commit, "go": runtime.Version(), "os": runtime.GOOS + "/" + runtime.GOARCH, "osVersion": osVersion(),
		"mime .png": mime.TypeByExtension(".png"), "mime .svg": mime.TypeByExtension(".svg"), "mime .ico": mime.TypeByExtension(".ico"), "mime .html": mime.TypeByExtension(".html"),
		"executable": exe, "workingDir": wd}
}

func (s *Server) diag(w http.ResponseWriter, r *http.Request) { writeJSON(w, Diag()) }

const selfTestPage = `<!doctype html><html><head><meta charset="utf-8"><title>s2mapgen self-test</title>
<style>body{font:14px/1.4 sans-serif;background:#1d2229;color:#e8ecf1;padding:20px;max-width:900px}pre{background:#14181d;padding:12px;border-radius:6px;white-space:pre-wrap}
.ok{color:#8fe0a0}.bad{color:#ff9d8e}button{font:inherit;padding:6px 12px}</style></head><body>
<h1>s2mapgen self-test</h1>
<p>This page asks the program for each icon file exactly like the browser does and shows what comes back. Copy the text below (or send a screenshot) when
the header logo of the generator shows a broken image. The same text is printed in the console window of the program.</p>
<p><img id="inline" width="32" height="32" alt="" src="data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="> a 1x1 picture embedded in this page (data: URL);
<img id="file" width="32" height="32" alt="" src="/logo-64.png"> the logo as a normal file request.</p>
<button id="run">Run again</button> <button id="copy">Copy the result</button>
<pre id="out">running ...</pre>
<script>
const out = document.getElementById("out");
const hex = u8 => Array.from(u8.slice(0, 8)).map(x => x.toString(16).padStart(2, "0")).join(" ");
async function fetchInfo(url) {
  try {
    const r = await fetch(url + "?selftest=" + Date.now(), { cache: "no-store" });
    const b = new Uint8Array(await r.arrayBuffer());
    return url + "  status=" + r.status + "  content-type=" + r.headers.get("content-type") + "  bytes=" + b.length + "  first bytes=" + hex(b);
  } catch (e) { return url + "  FETCH ERROR: " + e; }
}
function imgInfo(url) {
  return new Promise(res => { const i = new Image(); i.onload = () => res(url + "  <img> loaded, " + i.naturalWidth + "x" + i.naturalHeight); i.onerror = () => res(url + "  <img> FAILED to load"); i.src = url + "?img=" + Date.now(); });
}
async function run() {
  const lines = ["self-test " + new Date().toISOString(), "page: " + location.href, "browser: " + navigator.userAgent, "online: " + navigator.onLine,
    "header logo element in the generator page: see the generator page (the logo is inlined as data: since 0.1.1)"];
  try { const dg = await (await fetch("/api/diag")).json(); for (const k of Object.keys(dg)) lines.push("program " + k + ": " + dg[k]); } catch (e) { lines.push("program info: FETCH ERROR " + e); }
  for (const u of ["/logo-64.png", "/favicon-32.png", "/favicon.svg", "/api/ping"]) lines.push(await fetchInfo(u));
  for (const u of ["/logo-64.png", "/favicon-32.png", "/favicon.svg"]) lines.push(await imgInfo(u));
  const inl = document.getElementById("inline"), fl = document.getElementById("file");
  lines.push("inline 1x1 data: picture: " + (inl.complete && inl.naturalWidth > 0 ? "shown" : "NOT shown"));
  lines.push("logo file in this page: " + (fl.complete && fl.naturalWidth > 0 ? "shown" : "NOT shown"));
  const text = lines.join("\n");
  out.textContent = text;
  try { await fetch("/api/imgfail", { method: "POST", body: "self-test | " + text.replace(/\n/g, " // ") }); } catch (e) { /* ignore */ }
}
document.getElementById("run").onclick = run;
document.getElementById("copy").onclick = () => navigator.clipboard && navigator.clipboard.writeText(out.textContent);
run();
</script></body></html>`

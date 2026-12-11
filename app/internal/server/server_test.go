package server

import (
	"archive/zip"
	"bytes"
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func post(t *testing.T, h http.Handler, path, body string) *httptest.ResponseRecorder {
	req := httptest.NewRequest("POST", "http://127.0.0.1"+path, strings.NewReader(body))
	req.RemoteAddr = "127.0.0.1:4000"
	rec := httptest.NewRecorder()
	h.ServeHTTP(rec, req)
	return rec
}

func TestAPI(t *testing.T) {
	h := New().Handler()
	rec := post(t, h, "/api/generate", `{"seed":3,"preset":"gold_rush"}`)
	if rec.Code != 200 {
		t.Fatalf("generate: %d %s", rec.Code, rec.Body)
	}
	var out struct {
		Fairness struct {
			Fair     bool     `json:"fair"`
			Problems []string `json:"problems"`
		} `json:"fairness"`
	}
	if err := json.Unmarshal(rec.Body.Bytes(), &out); err != nil || !out.Fairness.Fair || out.Fairness.Problems == nil {
		t.Fatalf("bad fairness json: %v %s", err, rec.Body.String()[:200])
	}
	if rec := post(t, h, "/api/generate", `{"seed":3,"size":100}`); rec.Code != 400 || !strings.Contains(rec.Body.String(), "odd") {
		t.Fatalf("even size must be rejected in plain words: %d %s", rec.Code, rec.Body)
	}
	dir := t.TempDir()
	rec = post(t, h, "/api/export", `{"config":{"seed":3,"preset":"gold_rush","name":"a b/../c"},"dir":"`+filepath.ToSlash(dir)+`"}`)
	if rec.Code != 200 {
		t.Fatalf("export: %d %s", rec.Code, rec.Body)
	}
	for _, f := range []string{"a_b____c.s2m", "a_b____c.bmp", "a_b____c_fairness.json"} {
		if st, err := os.Stat(filepath.Join(dir, f)); err != nil || st.Size() == 0 {
			t.Errorf("missing %s", f)
		}
	}
	req := httptest.NewRequest("GET", "http://evil.example/api/info", nil)
	req.RemoteAddr = "127.0.0.1:4000"
	bad := httptest.NewRecorder()
	h.ServeHTTP(bad, req)
	if bad.Code != 403 {
		t.Errorf("foreign Host must be refused, got %d", bad.Code)
	}
}

func req(h http.Handler, method, url, remote, origin, body string) *httptest.ResponseRecorder {
	r := httptest.NewRequest(method, url, strings.NewReader(body))
	r.RemoteAddr = remote
	if origin != "" {
		r.Header.Set("Origin", origin)
	}
	w := httptest.NewRecorder()
	h.ServeHTTP(w, r)
	return w
}

func TestLANMode(t *testing.T) {
	s := New()
	s.LAN = true
	h := s.Handler()
	const lan = "http://192.168.1.221:18765"
	cases := []struct {
		name, method, url, remote, origin string
		want                              int
	}{
		{"remote private client may load the page", "GET", lan + "/", "192.168.1.50:5555", "", 200},
		{"public client is refused", "GET", lan + "/", "8.8.8.8:5555", "", 403},
		{"public host name is refused (DNS rebinding)", "GET", "http://evil.example:18765/", "192.168.1.50:5555", "", 403},
		{"cross-origin POST is refused", "POST", lan + "/api/generate", "192.168.1.50:5555", "http://evil.example", 403},
		{"same-origin POST works", "POST", lan + "/api/generate", "192.168.1.50:5555", lan, 200},
		{"remote export is refused", "POST", lan + "/api/export", "192.168.1.50:5555", lan, 403},
		{"remote quit is refused", "POST", lan + "/api/quit", "192.168.1.50:5555", lan, 403},
		{"remote open folder is refused", "POST", lan + "/api/openfolder", "192.168.1.50:5555", lan, 403},
		{"loopback client may still quit-guard pass", "POST", "http://127.0.0.1:18765/api/openfolder", "127.0.0.1:5555", "", 400},
	}
	for _, c := range cases {
		body := ""
		if strings.Contains(c.url, "generate") || strings.Contains(c.url, "export") {
			body = `{"seed":3,"preset":"gold_rush"}`
		}
		if got := req(h, c.method, c.url, c.remote, c.origin, body).Code; got != c.want {
			t.Errorf("%s: got %d want %d", c.name, got, c.want)
		}
	}
	w := req(h, "POST", lan+"/api/download", "192.168.1.50:5555", lan, `{"seed":3,"preset":"gold_rush","name":"../x y"}`)
	if w.Code != 200 || w.Header().Get("Content-Type") != "application/zip" || strings.Contains(w.Header().Get("Content-Disposition"), "..") {
		t.Fatalf("download: %d %v", w.Code, w.Header())
	}
	zr, err := zip.NewReader(bytes.NewReader(w.Body.Bytes()), int64(w.Body.Len()))
	if err != nil || len(zr.File) != 3 {
		t.Fatalf("zip: %v", err)
	}
	for _, f := range zr.File {
		if strings.ContainsAny(f.Name, "/\\") {
			t.Errorf("unsafe zip entry %q", f.Name)
		}
	}
	var info struct {
		Remote    bool   `json:"remote"`
		ExportDir string `json:"exportDir"`
	}
	_ = json.Unmarshal(req(h, "GET", lan+"/api/info", "192.168.1.50:5555", "", "").Body.Bytes(), &info)
	if !info.Remote || info.ExportDir != "" {
		t.Errorf("remote info leaks: %+v", info)
	}
	// the default (non-LAN) server refuses everything that is not loopback
	d := New().Handler()
	if got := req(d, "GET", lan+"/", "192.168.1.50:5555", "", "").Code; got != 403 {
		t.Errorf("default mode must refuse LAN clients, got %d", got)
	}
}

// The large preview's base layers (node colours and tree kinds) come from the thumbnail model: they must have the full size and must never reveal ore,
// fish or animals (same promise as the exported thumbnail; rock clumps take room from forests there too, as in the exported thumbnail).
func TestPreviewBaseHasNoResources(t *testing.T) {
	h := New().Handler()
	get := func(body string) (w int, base, trees string) {
		rec := post(t, h, "/api/generate", body)
		if rec.Code != 200 {
			t.Fatalf("generate: %d %s", rec.Code, rec.Body)
		}
		var out struct {
			Preview struct {
				W        int    `json:"w"`
				Base     string `json:"base"`
				TreeKind string `json:"treekind"`
			} `json:"preview"`
		}
		if err := json.Unmarshal(rec.Body.Bytes(), &out); err != nil {
			t.Fatal(err)
		}
		return out.Preview.W, out.Preview.Base, out.Preview.TreeKind
	}
	w, b1, t1 := get(`{"seed":4,"preset":"highlands","sliders":{"ore_mixing":0,"ore":20,"animals":0,"fish":0}}`)
	_, b2, t2 := get(`{"seed":4,"preset":"highlands","sliders":{"ore_mixing":100,"ore":100,"animals":100,"fish":100}}`)
	if want := (3*w*w + 2) / 3 * 4; len(b1) < want-8 || len(b1) > want+8 {
		t.Errorf("base has %d base64 chars for %d nodes", len(b1), w*w)
	}
	if b1 != b2 || t1 != t2 {
		t.Error("the large preview's base changed with ore, fish, rocks or animals: it would reveal resources")
	}
}

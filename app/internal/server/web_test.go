package server

import (
	"bytes"
	"encoding/base64"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"regexp"
	"strings"
	"testing"
)

func get(h http.Handler, target string) *httptest.ResponseRecorder {
	rec := httptest.NewRecorder()
	req := httptest.NewRequest("GET", target, nil)
	req.RemoteAddr, req.Host = "127.0.0.1:50000", "127.0.0.1:18765"
	h.ServeHTTP(rec, req)
	return rec
}

var dataURI = regexp.MustCompile(`(?:src|href)="data:([a-z/+]+);base64,([A-Za-z0-9+/=]+)"`)

// TestPageInlinesItsImages guards against a broken header logo or favicon (issue #23): the page carries the logo and both favicons as data: URIs, so no
// second request can fail, and they are byte-identical to the generated files in assets/icons.
func TestPageInlinesItsImages(t *testing.T) {
	h := New().Handler()
	page := get(h, "/")
	if page.Code != 200 || !strings.HasPrefix(page.Header().Get("Content-Type"), "text/html") {
		t.Fatalf("/: %d %s", page.Code, page.Header().Get("Content-Type"))
	}
	body := page.Body.String()
	if strings.Contains(body, "%%") {
		t.Error("a placeholder was not replaced")
	}
	icons := filepath.Join("..", "..", "..", "assets", "icons")
	want := []struct{ typ, file string }{{"image/png", "icon-64.png"}, {"image/png", "icon-32.png"}, {"image/svg+xml", "icon-small.svg"}}
	got := dataURI.FindAllStringSubmatch(body, -1)
	if len(got) != len(want) {
		t.Fatalf("expected %d inlined images (logo, favicon png, favicon svg), found %d", len(want), len(got))
	}
	for _, w := range want {
		ok := false
		ref, err := os.ReadFile(filepath.Join(icons, w.file))
		if err != nil {
			t.Fatal(err)
		}
		for _, g := range got {
			if g[1] != w.typ {
				continue
			}
			d, err := base64.StdEncoding.DecodeString(g[2])
			if err != nil {
				t.Fatal(err)
			}
			ok = ok || bytes.Equal(d, ref)
		}
		if !ok {
			t.Errorf("no inlined %s equal to assets/icons/%s (run tools/icons/make_icons.py)", w.typ, w.file)
		}
	}
}

// TestIconFilesAreServed: the three icon files also keep their own URLs (right type, intact bytes, also with a query string and the headers a
// browser sends for an image).
func TestIconFilesAreServed(t *testing.T) {
	h := New().Handler()
	icons := filepath.Join("..", "..", "..", "assets", "icons")
	for path, c := range map[string]struct{ typ, file string }{"/logo-64.png": {"image/png", "icon-64.png"}, "/favicon-32.png": {"image/png", "icon-32.png"}, "/favicon.svg": {"image/svg+xml", "icon-small.svg"}} {
		ref, err := os.ReadFile(filepath.Join(icons, c.file))
		if err != nil {
			t.Fatal(err)
		}
		for _, target := range []string{path, path + "?v=1"} {
			rec := httptest.NewRecorder()
			req := httptest.NewRequest("GET", target, nil)
			req.RemoteAddr, req.Host = "127.0.0.1:50000", "127.0.0.1:51001"
			// what Microsoft Edge sends for an <img>
			req.Header.Set("Accept", "image/avif,image/webp,image/apng,image/svg+xml,image/*,*/*;q=0.8")
			req.Header.Set("Referer", "http://127.0.0.1:51001/")
			req.Header.Set("Sec-Fetch-Site", "same-origin")
			req.Header.Set("Sec-Fetch-Mode", "no-cors")
			req.Header.Set("Sec-Fetch-Dest", "image")
			req.Header.Set("User-Agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 Edg/131.0.0.0")
			h.ServeHTTP(rec, req)
			if rec.Code != 200 || rec.Header().Get("Content-Type") != c.typ || !bytes.Equal(rec.Body.Bytes(), ref) {
				t.Errorf("%s: %d %q, %d bytes (want %s, %d bytes)", target, rec.Code, rec.Header().Get("Content-Type"), rec.Body.Len(), c.typ, len(ref))
			}
			if rec.Header().Get("X-Content-Type-Options") != "" || rec.Header().Get("Content-Security-Policy") != "" {
				t.Errorf("%s: a security header was added that could block the image", target)
			}
		}
	}
	if rec := get(h, "/other.png"); rec.Code != 404 {
		t.Errorf("unknown file: %d", rec.Code)
	}
}

// TestDiagnostics: the self-test page, the program info, the browser report and the --debug access log (issue #23).
func TestDiagnostics(t *testing.T) {
	s := New()
	s.Debug = true
	var lines []string
	s.Log = func(l string) { lines = append(lines, l) }
	h := s.Handler()

	req := httptest.NewRequest("GET", "/logo-64.png", nil)
	req.RemoteAddr, req.Host = "127.0.0.1:50000", "127.0.0.1:51001"
	req.Header.Set("Sec-Fetch-Dest", "image")
	req.Header.Set("User-Agent", "TestEdge/1.0")
	h.ServeHTTP(httptest.NewRecorder(), req)
	if len(lines) != 1 || !strings.Contains(lines[0], "/logo-64.png -> 200 image/png 1726 bytes") || !strings.Contains(lines[0], `sec-fetch-dest="image"`) || !strings.Contains(lines[0], "TestEdge/1.0") {
		t.Errorf("access log: %q", lines)
	}

	page := get(h, "/debug/assets")
	if page.Code != 200 || !strings.Contains(page.Body.String(), "self-test") || !strings.Contains(page.Body.String(), "/api/diag") {
		t.Errorf("/debug/assets: %d", page.Code)
	}
	dg := get(h, "/api/diag")
	if dg.Code != 200 || !strings.Contains(dg.Body.String(), `"mime .png"`) || !strings.Contains(dg.Body.String(), `"osVersion"`) {
		t.Errorf("/api/diag: %d %s", dg.Code, dg.Body)
	}

	lines = nil
	rep := httptest.NewRequest("POST", "/api/imgfail", strings.NewReader("header logo failed to load | TestEdge/1.0"))
	rep.RemoteAddr, rep.Host = "127.0.0.1:50000", "127.0.0.1:51001"
	rec := httptest.NewRecorder()
	h.ServeHTTP(rec, rep)
	found := false
	for _, l := range lines {
		found = found || strings.Contains(l, "[browser report] header logo failed to load")
	}
	if rec.Code != 204 || !found {
		t.Errorf("browser report: %d %q", rec.Code, lines)
	}

	// other computers (LAN mode) must not reach the diagnostics
	s.LAN = true
	remote := httptest.NewRequest("GET", "/debug/assets", nil)
	remote.RemoteAddr, remote.Host = "192.168.1.50:50000", "192.168.1.221:18765"
	rr := httptest.NewRecorder()
	h.ServeHTTP(rr, remote)
	if rr.Code != 403 {
		t.Errorf("remote /debug/assets: %d", rr.Code)
	}
}

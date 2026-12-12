package server

import (
	"net/http/httptest"
	"os"
	"path/filepath"
	"runtime"
	"strings"
	"testing"
)

// TestMain keeps the tests away from the real user settings.
func TestMain(m *testing.M) {
	dir, _ := os.MkdirTemp("", "s2settings")
	settingsPath = func() string { return filepath.Join(dir, "settings.json") }
	code := m.Run()
	_ = os.RemoveAll(dir)
	os.Exit(code)
}

func fakeEnv(goos, home string, dirs map[string]bool, env map[string]string, known string, files map[string]string) Env {
	return Env{GOOS: goos, Home: home, Getenv: func(k string) string { return env[k] },
		IsDir: func(p string) bool { return dirs[p] },
		ReadFile: func(p string) ([]byte, error) {
			if f, ok := files[p]; ok {
				return []byte(f), nil
			}
			return nil, os.ErrNotExist
		},
		KnownDocuments: func() string { return known }}
}

func TestWindowsRedirectedDocuments(t *testing.T) {
	j := filepath.Join
	home := j("C:", "Users", "kasper")
	oneDrive := j("C:", "Users", "kasper", "OneDrive")
	// Documents redirected to OneDrive: the registry says so, the game's S2 folder is there
	known := j(oneDrive, "Documents")
	e := fakeEnv("windows", home, map[string]bool{known: true, j(known, "S2"): true, j(home, "Documents"): true},
		map[string]string{"USERPROFILE": home, "OneDrive": oneDrive}, known, nil)
	if got, want := DefaultExportDirFor(e), j(known, "S2", "maps"); got != want {
		t.Errorf("redirected Documents: got %s, want %s", got, want)
	}
	// an existing S2\maps in the classic place wins over a redirected folder without S2
	classic := j(home, "Documents")
	e = fakeEnv("windows", home, map[string]bool{known: true, classic: true, j(classic, "S2", "maps"): true},
		map[string]string{"USERPROFILE": home}, known, nil)
	if got, want := DefaultExportDirFor(e), j(classic, "S2", "maps"); got != want {
		t.Errorf("existing S2\\maps: got %s, want %s", got, want)
	}
	// registry unavailable, OneDrive environment variable only
	e = fakeEnv("windows", home, map[string]bool{known: true}, map[string]string{"OneDrive": oneDrive, "USERPROFILE": home}, "", nil)
	if got, want := DefaultExportDirFor(e), j(known, "S2", "maps"); got != want {
		t.Errorf("OneDrive variable: got %s, want %s", got, want)
	}
	// nothing exists: the home folder, never a protected location
	e = fakeEnv("windows", home, nil, map[string]string{"USERPROFILE": home}, "", nil)
	if got := DefaultExportDirFor(e); got != home {
		t.Errorf("nothing found: got %s, want %s", got, home)
	}
}

func TestLinuxXDGDocuments(t *testing.T) {
	home := "/home/u"
	files := map[string]string{filepath.Join(home, ".config", "user-dirs.dirs"): "XDG_DESKTOP_DIR=\"$HOME/Desktop\"\nXDG_DOCUMENTS_DIR=\"$HOME/Dokumente\"\n"}
	e := fakeEnv("linux", home, map[string]bool{filepath.Join(home, "Dokumente"): true}, nil, "", files)
	if got, want := DefaultExportDirFor(e), filepath.Join(home, "Dokumente", "S2", "maps"); got != want {
		t.Errorf("XDG: got %s, want %s", got, want)
	}
}

func TestExpandDir(t *testing.T) {
	e := fakeEnv("windows", "/h", nil, map[string]string{"USERPROFILE": "/h/u"}, "", nil)
	for in, want := range map[string]string{`"/x/y"`: "/x/y", "~/maps": "/h/maps", "%USERPROFILE%/maps": "/h/u/maps", "%UNKNOWN%/m": "%UNKNOWN%/m", "  /a ": "/a"} {
		if got := ExpandDir(e, in); got != want {
			t.Errorf("ExpandDir(%q) = %q, want %q", in, got, want)
		}
	}
}

func TestCheckWritableAndReason(t *testing.T) {
	dir := t.TempDir()
	if err := CheckWritable(filepath.Join(dir, "not", "yet", "there")); err != nil {
		t.Errorf("a creatable folder was rejected: %v", err)
	}
	if _, err := os.Stat(filepath.Join(dir, "not")); err == nil {
		t.Error("the check created folders")
	}
	if left, _ := filepath.Glob(filepath.Join(dir, ".s2mapgen-write-test-*")); len(left) != 0 {
		t.Errorf("test file left behind: %v", left)
	}
	file := filepath.Join(dir, "f")
	_ = os.WriteFile(file, nil, 0o644)
	if err := CheckWritable(file); err == nil {
		t.Error("a file is not a folder")
	}
	if os.Getuid() != 0 && runtime.GOOS != "windows" {
		ro := filepath.Join(dir, "ro")
		_ = os.Mkdir(ro, 0o555)
		err := CheckWritable(ro)
		if err == nil {
			t.Fatal("read-only folder accepted")
		}
		if r := Reason(err); !strings.Contains(r, "access denied") {
			t.Errorf("reason %q", r)
		}
	}
	if h := Hint("windows"); !strings.Contains(h, "Controlled folder access") || !strings.Contains(h, "Download map") {
		t.Errorf("windows hint: %s", h)
	}
}

func TestExportRemembersFolderAndExplainsFailure(t *testing.T) {
	h := New().Handler()
	dir := t.TempDir()
	rec := post(t, h, "/api/export", `{"config":{"seed":3,"preset":"gold_rush"},"dir":"`+filepath.ToSlash(dir)+`"}`)
	if rec.Code != 200 {
		t.Fatalf("export: %d %s", rec.Code, rec.Body)
	}
	if got := ExportDir(); got != dir {
		t.Errorf("remembered folder %q, want %q", got, dir)
	}
	rec = post(t, h, "/api/checkdir", `{"dir":"`+filepath.ToSlash(dir)+`"}`)
	if rec.Code != 200 || !strings.Contains(rec.Body.String(), `"ok":true`) {
		t.Errorf("checkdir: %d %s", rec.Code, rec.Body)
	}
	rec = post(t, h, "/api/export", `{"config":{"seed":3,"preset":"gold_rush"},"dir":"relative/path"}`)
	if rec.Code != 400 || !strings.Contains(rec.Body.String(), "full path") {
		t.Errorf("relative path: %d %s", rec.Code, rec.Body)
	}
	if os.Getuid() != 0 && runtime.GOOS != "windows" {
		ro := filepath.Join(dir, "ro")
		_ = os.Mkdir(ro, 0o555)
		rec = post(t, h, "/api/export", `{"config":{"seed":3,"preset":"gold_rush"},"dir":"`+filepath.ToSlash(ro)+`"}`)
		if rec.Code != 500 || !strings.Contains(rec.Body.String(), ro) || !strings.Contains(rec.Body.String(), "Download map") {
			t.Errorf("read-only export: %d %s", rec.Code, rec.Body)
		}
	}
}

func TestIconFilesAreServed(t *testing.T) {
	h := New().Handler()
	for path, typ := range map[string]string{"/favicon.svg": "image/svg+xml", "/favicon-32.png": "image/png", "/logo-64.png": "image/png"} {
		rec := httptest.NewRecorder()
		req := httptest.NewRequest("GET", path, nil)
		req.RemoteAddr, req.Host = "127.0.0.1:50000", "127.0.0.1:18765"
		h.ServeHTTP(rec, req)
		if rec.Code != 200 || !strings.HasPrefix(rec.Header().Get("Content-Type"), typ) || rec.Body.Len() == 0 {
			t.Errorf("%s: %d %s", path, rec.Code, rec.Header().Get("Content-Type"))
		}
	}
	rec := httptest.NewRecorder()
	req := httptest.NewRequest("GET", "/other.png", nil)
	req.RemoteAddr, req.Host = "127.0.0.1:50000", "127.0.0.1:18765"
	h.ServeHTTP(rec, req)
	if rec.Code != 404 {
		t.Errorf("unknown file: %d", rec.Code)
	}
}

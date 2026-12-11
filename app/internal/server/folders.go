package server

import (
	"encoding/json"
	"errors"
	"fmt"
	"io/fs"
	"os"
	"path/filepath"
	"regexp"
	"runtime"
	"strings"
	"syscall"
)

// Env is everything the export-folder logic needs from the machine, so the rules can be tested with a fake one.
type Env struct {
	GOOS           string
	Home           string
	Getenv         func(string) string
	IsDir          func(string) bool
	ReadFile       func(string) ([]byte, error)
	KnownDocuments func() string // Windows: the Documents folder from the registry (follows folder redirection, OneDrive); empty elsewhere
}

// SystemEnv is the real machine.
func SystemEnv() Env {
	home, _ := os.UserHomeDir()
	return Env{GOOS: runtime.GOOS, Home: home, Getenv: os.Getenv, ReadFile: os.ReadFile, KnownDocuments: knownDocuments,
		IsDir: func(p string) bool { st, err := os.Stat(p); return err == nil && st.IsDir() }}
}

var xdgDocuments = regexp.MustCompile(`(?m)^\s*XDG_DOCUMENTS_DIR\s*=\s*"([^"]+)"`)

// DocumentsCandidates lists the places "Documents" can really be, most reliable first: Windows redirects it (OneDrive, folder redirection) away from
// %USERPROFILE%\Documents, Linux uses XDG user-dirs, macOS has ~/Documents.
func DocumentsCandidates(e Env) []string {
	var c []string
	add := func(p string) {
		if p = strings.TrimSpace(p); p == "" {
			return
		}
		for _, q := range c {
			if strings.EqualFold(q, p) {
				return
			}
		}
		c = append(c, p)
	}
	switch e.GOOS {
	case "windows":
		if e.KnownDocuments != nil {
			add(e.KnownDocuments())
		}
		for _, k := range []string{"OneDriveConsumer", "OneDrive", "OneDriveCommercial"} {
			if v := e.Getenv(k); v != "" {
				add(filepath.Join(v, "Documents"))
			}
		}
		if v := e.Getenv("USERPROFILE"); v != "" {
			add(filepath.Join(v, "Documents"))
		}
	case "linux":
		if b, err := e.ReadFile(filepath.Join(e.Home, ".config", "user-dirs.dirs")); err == nil {
			if m := xdgDocuments.FindSubmatch(b); m != nil {
				add(filepath.Clean(strings.NewReplacer("$HOME", e.Home, "${HOME}", e.Home).Replace(string(m[1]))))
			}
		}
	}
	if e.Home != "" {
		add(filepath.Join(e.Home, "Documents"))
	}
	return c
}

// DefaultExportDirFor chooses the folder the game reads user maps from (<Documents>\S2\maps): an existing one wins, then an existing S2 folder,
// then the first Documents folder that exists (the folder is created on export); the home folder is the last resort.
func DefaultExportDirFor(e Env) string {
	docs := DocumentsCandidates(e)
	for _, d := range docs {
		if p := filepath.Join(d, "S2", "maps"); e.IsDir(p) {
			return p
		}
	}
	for _, d := range docs {
		if e.IsDir(filepath.Join(d, "S2")) {
			return filepath.Join(d, "S2", "maps")
		}
	}
	for _, d := range docs {
		if e.IsDir(d) {
			return filepath.Join(d, "S2", "maps")
		}
	}
	if e.Home != "" {
		return e.Home
	}
	return "."
}

// DefaultExportDir is DefaultExportDirFor on this machine.
func DefaultExportDir() string { return DefaultExportDirFor(SystemEnv()) }

var percentVar = regexp.MustCompile(`%([A-Za-z0-9_]+)%`)

// ExpandDir turns what a user types into a folder path: ~ and %VAR% are expanded, quotes around the path (copied from Explorer) are dropped.
func ExpandDir(e Env, s string) string {
	s = strings.Trim(strings.TrimSpace(s), `"`)
	if s == "~" || strings.HasPrefix(s, "~/") || strings.HasPrefix(s, `~\`) {
		s = e.Home + s[1:]
	}
	return percentVar.ReplaceAllStringFunc(s, func(m string) string {
		if v := e.Getenv(m[1 : len(m)-1]); v != "" {
			return v
		}
		return m
	})
}

// Reason turns a file-system error into a sentence a player understands.
func Reason(err error) string {
	switch {
	case errors.Is(err, fs.ErrPermission), errors.Is(err, syscall.EACCES), errors.Is(err, syscall.EPERM):
		return "access denied (this program is not allowed to write there)"
	case errors.Is(err, fs.ErrNotExist):
		return "the folder does not exist and could not be created"
	}
	var pe *fs.PathError
	if errors.As(err, &pe) {
		return pe.Err.Error()
	}
	return err.Error()
}

// Hint says what to do when writing to a folder failed.
func Hint(goos string) string {
	h := "Choose another folder, or use \"Download map (.zip)\": the browser saves it in your Downloads folder without any special rights."
	if goos == "windows" {
		h += " If this is your Documents folder, Windows Security may be blocking the program (Virus & threat protection → Ransomware protection → Controlled folder access): allow s2mapgen.exe there. Running as administrator should not be needed."
	}
	return h
}

// CheckWritable tests, without leaving anything behind, whether files can be created in dir (or, if it does not exist yet, in the nearest existing parent).
func CheckWritable(dir string) error {
	probe := dir
	for {
		st, err := os.Stat(probe)
		if err == nil {
			if !st.IsDir() {
				return fmt.Errorf("%s is not a folder", probe)
			}
			break
		}
		parent := filepath.Dir(probe)
		if parent == probe {
			return err
		}
		probe = parent
	}
	f, err := os.CreateTemp(probe, ".s2mapgen-write-test-*")
	if err != nil {
		return err
	}
	name := f.Name()
	_ = f.Close()
	return os.Remove(name)
}

// settings are remembered between runs in <user config dir>/s2mapgen/settings.json.
type settings struct {
	ExportDir string `json:"exportDir,omitempty"`
}

// settingsPath is a variable so that tests can redirect it.
var settingsPath = func() string {
	d, err := os.UserConfigDir()
	if err != nil {
		return ""
	}
	return filepath.Join(d, "s2mapgen", "settings.json")
}

func loadSettings() (s settings) {
	if p := settingsPath(); p != "" {
		if b, err := os.ReadFile(p); err == nil {
			_ = json.Unmarshal(b, &s)
		}
	}
	return
}

func saveSettings(s settings) {
	p := settingsPath()
	if p == "" {
		return
	}
	if b, err := json.MarshalIndent(s, "", " "); err == nil && os.MkdirAll(filepath.Dir(p), 0o755) == nil {
		_ = os.WriteFile(p, append(b, '\n'), 0o644)
	}
}

// ExportDir is the remembered export folder, or the default.
func ExportDir() string {
	if d := loadSettings().ExportDir; d != "" {
		return d
	}
	return DefaultExportDir()
}

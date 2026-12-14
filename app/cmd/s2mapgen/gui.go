package main

import (
	"context"
	"encoding/json"
	"flag"
	"fmt"
	"net"
	"net/http"
	"os"
	"path/filepath"
	"sort"
	"strconv"
	"strings"
	"time"

	"s2mapgen/internal/gen"
	"s2mapgen/internal/server"
)

// instanceFile stores the port of a running instance so that a second start only re-opens its page.
func instanceFile() string {
	d, err := os.UserConfigDir()
	if err != nil {
		d = os.TempDir()
	}
	return filepath.Join(d, "s2mapgen", "instance")
}

// existingInstance reports a running instance (from the instance file) and its version.
func existingInstance() (url, version string, ok bool) {
	b, err := os.ReadFile(instanceFile())
	if err != nil {
		return "", "", false
	}
	port, err := strconv.Atoi(strings.TrimSpace(string(b)))
	if err != nil {
		return "", "", false
	}
	url = fmt.Sprintf("http://127.0.0.1:%d/", port)
	c := http.Client{Timeout: 1500 * time.Millisecond}
	resp, err := c.Get(url + "api/ping")
	if err != nil {
		return "", "", false
	}
	defer resp.Body.Close()
	var ping struct {
		Version string `json:"version"`
	}
	_ = json.NewDecoder(resp.Body).Decode(&ping)
	return url, ping.Version, resp.StatusCode == 200
}

// runGUI starts the local web UI: 127.0.0.1 only, a free port, the default browser, single instance, exits when the page is closed.
func runGUI(args []string) error {
	fs := flag.NewFlagSet("gui", flag.ContinueOnError)
	noBrowser := fs.Bool("no-browser", false, "do not open the browser")
	port := fs.Int("port", 0, "port (default: any free port)")
	lan := fs.Bool("lan", false, "ALSO accept connections from other computers on the local network (private addresses only; remote users can generate and download maps, not export or quit). Trusted home networks only.")
	debug := fs.Bool("debug", false, "print every request (path, status, content type, user agent, Sec-Fetch headers) to this console; for bug reports")
	idle := fs.Int("idle", 60, "exit when the page has been gone for this many seconds")
	if err := fs.Parse(args); err != nil {
		return err
	}
	if url, ver, ok := existingInstance(); ok {
		fmt.Printf("s2mapgen %s is already running at %s - this program (%s) did not start a second one and only opens that page.\n", ver, url, server.Version)
		fmt.Println("To start this version: press Quit in the page of the running one (or end its process), then start this program again.")
		if !*noBrowser {
			server.OpenURL(url)
		}
		return nil
	}
	bind := "127.0.0.1"
	if *lan {
		bind = "0.0.0.0"
	}
	ln, err := net.Listen("tcp", fmt.Sprintf("%s:%d", bind, *port))
	if err != nil {
		return fmt.Errorf("could not open a local port: %w", err)
	}
	p := ln.Addr().(*net.TCPAddr).Port
	_ = os.MkdirAll(filepath.Dir(instanceFile()), 0o755)
	_ = os.WriteFile(instanceFile(), []byte(strconv.Itoa(p)), 0o644)
	defer os.Remove(instanceFile())
	s := server.New()
	s.LAN = *lan
	s.Debug = *debug
	if *debug {
		d := server.Diag()
		keys := make([]string, 0, len(d))
		for k := range d {
			keys = append(keys, k)
		}
		sort.Strings(keys)
		for _, k := range keys {
			fmt.Printf("debug: %s = %s\n", k, d[k])
		}
	}
	s.WatchIdle(time.Duration(*idle) * time.Second)
	srv := &http.Server{Handler: s.Handler(), ReadHeaderTimeout: 10 * time.Second}
	url := fmt.Sprintf("http://127.0.0.1:%d/", p)
	fmt.Printf("Settlers II map generator %s (algo %s) running at %s\n", server.Version, gen.Algo, url)
	fmt.Printf("If an image or page looks broken, open %sdebug/assets in a browser tab (a self-test) and send its text; --debug prints every request here.\n", url)
	if *lan {
		fmt.Println("LAN mode: reachable from private networks only. Other computers open:")
		addrs, _ := net.InterfaceAddrs()
		for _, a := range addrs {
			if ipn, ok := a.(*net.IPNet); ok && ipn.IP.To4() != nil && ipn.IP.IsPrivate() {
				fmt.Printf("  http://%s:%d/\n", ipn.IP, p)
			}
		}
	}
	if !*noBrowser {
		server.OpenURL(url)
	}
	go func() {
		<-s.Done()
		ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
		defer cancel()
		_ = srv.Shutdown(ctx)
	}()
	if err := srv.Serve(ln); err != nil && err != http.ErrServerClosed {
		return err
	}
	return nil
}

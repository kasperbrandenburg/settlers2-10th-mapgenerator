package main

import (
	"context"
	"flag"
	"fmt"
	"net"
	"net/http"
	"os"
	"path/filepath"
	"strconv"
	"time"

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

func existingInstance() (string, bool) {
	b, err := os.ReadFile(instanceFile())
	if err != nil {
		return "", false
	}
	port, err := strconv.Atoi(string(b))
	if err != nil {
		return "", false
	}
	url := fmt.Sprintf("http://127.0.0.1:%d/", port)
	c := http.Client{Timeout: 1500 * time.Millisecond}
	resp, err := c.Get(url + "api/ping")
	if err != nil {
		return "", false
	}
	resp.Body.Close()
	return url, resp.StatusCode == 200
}

// runGUI starts the local web UI: 127.0.0.1 only, a free port, the default browser, single instance, exits when the page is closed.
func runGUI(args []string) error {
	fs := flag.NewFlagSet("gui", flag.ContinueOnError)
	noBrowser := fs.Bool("no-browser", false, "do not open the browser")
	port := fs.Int("port", 0, "port (default: any free port)")
	lan := fs.Bool("lan", false, "ALSO accept connections from other computers on the local network (private addresses only; remote users can generate and download maps, not export or quit). Trusted home networks only.")
	idle := fs.Int("idle", 60, "exit when the page has been gone for this many seconds")
	if err := fs.Parse(args); err != nil {
		return err
	}
	if url, ok := existingInstance(); ok {
		fmt.Println("already running:", url)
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
	s.WatchIdle(time.Duration(*idle) * time.Second)
	srv := &http.Server{Handler: s.Handler(), ReadHeaderTimeout: 10 * time.Second}
	url := fmt.Sprintf("http://127.0.0.1:%d/", p)
	fmt.Println("Settlers II map generator running at", url)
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

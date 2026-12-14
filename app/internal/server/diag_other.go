//go:build !windows

package server

// osVersion describes the operating system where the standard library cannot (Windows reads the registry).
func osVersion() string { return "" }

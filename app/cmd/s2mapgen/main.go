// Command s2mapgen is the Settlers II 10th Anniversary map generator: `s2mapgen` opens the GUI, `s2mapgen generate` runs headless.
package main

import (
	"fmt"
	"os"
	"runtime"

	"s2mapgen/internal/gen"
	"s2mapgen/internal/server"
)

func main() {
	args := os.Args[1:]
	if len(args) > 0 && (args[0] == "--version" || args[0] == "-version" || args[0] == "-v" || args[0] == "version") {
		fmt.Printf("s2mapgen %s (commit %s, built %s, generator algo %s, %s %s/%s)\n", server.Version, server.Commit, server.BuildDate, gen.Algo, runtime.Version(), runtime.GOOS, runtime.GOARCH)
		fmt.Printf("Copyright %s - Apache License 2.0 - %s\n", server.Credit, server.RepoURL)
		return
	}
	if len(args) > 0 && args[0] == "generate" {
		if err := runGenerate(args[1:]); err != nil {
			fmt.Fprintln(os.Stderr, "error:", err)
			os.Exit(1)
		}
		return
	}
	if err := runGUI(args); err != nil {
		fmt.Fprintln(os.Stderr, "error:", err)
		os.Exit(1)
	}
}

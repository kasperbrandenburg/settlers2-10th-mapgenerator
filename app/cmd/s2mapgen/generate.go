package main

import (
	"crypto/sha256"
	"encoding/json"
	"flag"
	"fmt"
	"os"
	"path/filepath"
	"strconv"
	"strings"

	"s2mapgen/internal/gen"
)

type setFlags map[string]int

func (s setFlags) String() string { return "" }
func (s setFlags) Set(v string) error {
	k, val, ok := strings.Cut(v, "=")
	if !ok {
		return fmt.Errorf("--set wants slider=value")
	}
	n, err := strconv.Atoi(val)
	s[k] = n
	return err
}

type rollFlags map[string]uint32

func (s rollFlags) String() string { return "" }
func (s rollFlags) Set(v string) error {
	k, val, ok := strings.Cut(v, "=")
	if !ok {
		return fmt.Errorf("--roll wants group=number")
	}
	n, err := strconv.ParseUint(val, 10, 32)
	s[k] = uint32(n)
	return err
}

// runGenerate implements `s2mapgen generate OUTDIR [--config f.json] [--seed N] [--preset P] [--size N] [--players N] [--terrain T] [--name NAME] [--set slider=v] [--hash]`.
func runGenerate(args []string) error {
	fs := flag.NewFlagSet("generate", flag.ContinueOnError)
	cfgFile := fs.String("config", "", "JSON config file")
	seed := fs.Int("seed", -1, "seed")
	preset := fs.String("preset", "", "preset")
	size := fs.Int("size", 0, "size (odd, 81..255)")
	players := fs.Int("players", 0, "players (2 or 4)")
	terrain := fs.String("terrain", "", "terrain type")
	name := fs.String("name", "", "map name")
	layout := fs.String("layout", "", "layout: ragged, river, archipelago, lakes, walls, seafaring, classic")
	allowUnfair := fs.Bool("allow-unfair", false, "write the map even if it fails the fairness gate (never for distribution)")
	hash := fs.Bool("hash", false, "print sha256 of the files")
	sets := setFlags{}
	fs.Var(sets, "set", "slider=value (repeatable)")
	rolls := rollFlags{}
	fs.Var(rolls, "roll", "group=number: re-roll one group of random streams (land, islands, harbors, ore, forest, stones, animals, decor), repeatable")
	// the output directory is the first positional argument
	var out string
	if len(args) > 0 && !strings.HasPrefix(args[0], "-") {
		out, args = args[0], args[1:]
	}
	if err := fs.Parse(args); err != nil {
		return err
	}
	if out == "" {
		return fmt.Errorf("usage: s2mapgen generate OUTDIR [options]")
	}
	cfg := gen.Config{Seed: 1, Sliders: map[string]int{}}
	if *cfgFile != "" {
		b, err := os.ReadFile(*cfgFile)
		if err != nil {
			return err
		}
		if err := json.Unmarshal(b, &cfg); err != nil {
			return err
		}
	}
	if *seed >= 0 {
		cfg.Seed = uint32(*seed)
	}
	if *preset != "" {
		cfg.Preset = *preset
	}
	if *size != 0 {
		cfg.Size = *size
	}
	if *players != 0 {
		cfg.Players = *players
	}
	if *terrain != "" {
		cfg.Terrain = *terrain
	}
	if *name != "" {
		cfg.Name = *name
	}
	if *layout != "" {
		cfg.Layout = *layout
	}
	for k, v := range sets {
		if cfg.Sliders == nil {
			cfg.Sliders = map[string]int{}
		}
		cfg.Sliders[k] = v
	}
	for k, v := range rolls {
		if cfg.Rolls == nil {
			cfg.Rolls = map[string]uint32{}
		}
		cfg.Rolls[k] = v
	}
	r, err := gen.Generate(cfg)
	if err != nil {
		return err
	}
	if !r.Report.Fair && !*allowUnfair {
		return fmt.Errorf("this map fails the fairness gate (%s); try another --seed or use --allow-unfair", strings.Join(r.Report.Problems, "; "))
	}
	s2m, bmp := r.Files()
	if err := os.MkdirAll(out, 0o755); err != nil {
		return err
	}
	if err := os.WriteFile(filepath.Join(out, r.Cfg.Name+".s2m"), s2m, 0o644); err != nil {
		return err
	}
	if err := os.WriteFile(filepath.Join(out, r.Cfg.Name+".bmp"), bmp, 0o644); err != nil {
		return err
	}
	rep, _ := json.MarshalIndent(map[string]interface{}{"config": r.Cfg, "algo": gen.Algo, "fairness": r.Report}, "", " ")
	if err := os.WriteFile(filepath.Join(out, r.Cfg.Name+"_fairness.json"), append(rep, '\n'), 0o644); err != nil {
		return err
	}
	water := 0
	for _, w := range r.Water {
		if w {
			water++
		}
	}
	fmt.Printf("%s: %dx%d, %dp, water %d, deposits %d (stones %d), goods %d, doodads %d, continents %d; fair=%v %v\n", r.Cfg.Name, r.G.W, r.G.W, r.Cfg.Players,
		water, len(r.Deposits), len(r.Stones), len(r.Res), len(r.Doodads), len(r.Recs), r.Report.Fair, r.Report.Problems)
	if *hash {
		fmt.Printf("sha256 s2m %x\nsha256 bmp %x\n", sha256.Sum256(s2m), sha256.Sum256(bmp))
	}
	return nil
}

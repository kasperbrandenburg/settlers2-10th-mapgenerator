package gen

import (
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"os"
	"testing"
)

type goldenCase struct {
	Config Config `json:"config"`
	S2M    string `json:"sha256_s2m"`
	BMP    string `json:"sha256_bmp"`
	Fair   bool   `json:"fair"`
}

// TestGolden checks every config of tests/golden/golden.json (produced by the Python oracle, tools/s2m_golden.py) byte for byte.
func TestGolden(t *testing.T) {
	b, err := os.ReadFile("../../../tests/golden/golden.json")
	if err != nil {
		t.Fatal(err)
	}
	var f struct {
		Algo  string       `json:"algo"`
		Cases []goldenCase `json:"cases"`
	}
	if err := json.Unmarshal(b, &f); err != nil {
		t.Fatal(err)
	}
	if f.Algo != Algo {
		t.Fatalf("golden file is for algo %s, code is %s", f.Algo, Algo)
	}
	for _, c := range f.Cases {
		c := c
		t.Run(c.Config.Name, func(t *testing.T) {
			if testing.Short() && c.Config.Size > 200 {
				t.Skip("large map")
			}
			t.Parallel()
			r, err := Generate(c.Config)
			if err != nil {
				t.Fatal(err)
			}
			s2m, bmp := r.Files()
			if got := hex.EncodeToString(sum(s2m)); got != c.S2M {
				t.Errorf("s2m hash %s, want %s", got, c.S2M)
			}
			if got := hex.EncodeToString(sum(bmp)); got != c.BMP {
				t.Errorf("bmp hash %s, want %s", got, c.BMP)
			}
			if r.Report.Fair != c.Fair {
				t.Errorf("fair %v, want %v (%v)", r.Report.Fair, c.Fair, r.Report.Problems)
			}
		})
	}
}

func sum(b []byte) []byte { h := sha256.Sum256(b); return h[:] }

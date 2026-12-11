# Rule: coordinates, hex grid, mirror, and the editor's y-flip

**Status:** ✅ (hex geometry exact on 408,825 shipped-map cells; Fine mapping verified by the user's editor-saved start; y-flip verified on screenshots + shipped bitmaps).
Old docs: `16` §16.7/§16.10, `17` §17.8 ("Orientation").

## Rule
- The logical grid is **w×h nodes on a hex lattice; odd rows (y&1 = 1) are shifted right by half a node.**
- Node (x, y) sits at elevation-grid point **(4x + 2·(y&1), 4y)** of the (4w+1)×(4h+1) elevation array.
- Six neighbours, `o = y & 1`: E (x+1, y) · W (x−1, y) · NE (x+o, y−1) · NW (x−1+o, y−1) · SE (x+o, y+1) · SW (x−1+o, y+1).
  In **fine-grid offsets** these are (±4,0) and (±2,±4) — valid at every fine point, not only at nodes.
- **Logic coordinates** (x, y) are what the file stores (start positions, flags). The editor status bar defaults to **Fine** = (4x + 2·(y&1), 4y). Hovering gives the *3D-surface* position under the mouse, so it is a few units off; never rely on typed Fine coordinates for navigation — use **Go to ▸ Player N** pins instead.
- **y-flip:** the editor draws **higher logic y upwards** (screen-up = +y); x is not flipped. Consequence: all direction names in this repo (N/S/NE/SW …) are **memory directions** (N = smaller y); on screen they appear mirrored vertically (memory-NE is drawn at the lower right). The shipped preview bitmaps follow the editor (BMP row 0 = map row 0, bottom-up in the file).
- **Point-symmetric mirror** for two-player maps: node (x, y) ↔ **(w−1−x−(y&1), h−1−y)** (125: `124−x−(y&1), 124−y`); in fine coordinates (X, Y) ↔ (4(w−1)−X, 4(h−1)−Y) = (496−X, 496−Y). The elevation array is 501 wide, the symmetric centre is 248, not 250: fine points 497–500 have no mirror.
- Hex distance between nodes (approx): via fine coordinates, `dy = |ΔY|/4`, `dx = max(0, |ΔX| − 2·dy)/4`, distance `dy + dx` (`s2m_gen.hex_dist_nodes`).

## Evidence
`tools/s2m_derive.py` (neighbours + water/coastal reproduce stored flags exactly). User-saved start (21,27) = Fine (86,108) (E-RB-3). Probe2 screenshots (Go to ▸ Player 3: shore memory-south of the pin appears at the screen top; E-M1-5). Shipped bitmaps agree with the water flags 0.92–0.96 when BMP file row = memory y vs 0.59–0.78 flipped (E-M1-6).

## Guarded by
`run_checks.py` (derive, point-symmetry of generated elevation).

## Open
Wrap-around at map edges (not used; shipped maps are islands/bordered).

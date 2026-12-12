#!/bin/sh
# Release build: cross-compiles the single binary for every supported OS/arch (pure Go, CGO off), packs it with LICENSE, NOTICE and README into
# archives (zip for Windows, tar.gz for Linux/macOS), (a universal macOS binary only with UNIVERSAL=1 on a Mac), and writes SHA256SUMS. Everything lands in ./dist (git-ignored).
#
#   ./build.sh                  all targets, version from `git describe` (or 0.1.0-dev)
#   VERSION=0.1.0 ./build.sh    explicit version (the release workflow passes the tag without the leading "v")
#   TARGETS="darwin/arm64 linux/amd64" ./build.sh    only these targets
#
# The binaries are not signed or notarised (see docs/release.md). The Wine/editor automation driver (tools/winedriver) needs Go 1.20 and is never part of a release.
set -eu
cd "$(dirname "$0")"
ROOT="$(cd .. && pwd)"
VERSION="${VERSION:-$(git -C "$ROOT" describe --tags --always --dirty 2>/dev/null | sed 's/^v//' || true)}"
[ -n "$VERSION" ] || VERSION="0.1.0-dev"
COMMIT="${COMMIT:-$(git -C "$ROOT" rev-parse --short=12 HEAD 2>/dev/null || echo unknown)}"
if [ -n "${SOURCE_DATE_EPOCH:-}" ]; then
  DATE="$(date -u -r "$SOURCE_DATE_EPOCH" +%Y-%m-%dT%H:%M:%SZ 2>/dev/null || date -u -d "@$SOURCE_DATE_EPOCH" +%Y-%m-%dT%H:%M:%SZ)"
else
  DATE="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
fi
TARGETS="${TARGETS:-windows/amd64 windows/arm64 linux/amd64 linux/arm64 darwin/amd64 darwin/arm64}"
PKG=s2mapgen/internal/server
LDFLAGS="-s -w -X $PKG.Version=$VERSION -X $PKG.Commit=$COMMIT -X $PKG.BuildDate=$DATE"

sha256() { if command -v sha256sum >/dev/null 2>&1; then sha256sum "$@"; else shasum -a 256 "$@"; fi; }

rm -rf dist
mkdir -p dist/bin dist/stage dist/release
echo "s2mapgen $VERSION (commit $COMMIT, $DATE)"

pack() { # pack <os> <arch-label> <binary path> <ext>
  os=$1; label=$2; bin=$3; ext=$4
  name="s2mapgen-$VERSION-$os-$label"
  dir="dist/stage/$name"
  mkdir -p "$dir"
  cp "$bin" "$dir/s2mapgen$ext"
  cp "$ROOT/LICENSE" "$ROOT/NOTICE" "$ROOT/README.md" "$dir/"
  if [ -f "$ROOT/CHANGELOG.md" ]; then cp "$ROOT/CHANGELOG.md" "$dir/"; fi
  if [ "$os" = windows ]; then cp README_FIRST_windows.txt "$dir/README_FIRST.txt"; fi
  if [ "$os" = windows ]; then
    (cd dist/stage && zip -q -r "../release/$name.zip" "$name")
  else
    (cd dist/stage && tar -czf "../release/$name.tar.gz" "$name")
  fi
  echo "packed dist/release/$name"
}

for t in $TARGETS; do
  os=${t%/*}; arch=${t#*/}; ext=""
  if [ "$os" = windows ]; then ext=".exe"; fi
  out="dist/bin/s2mapgen-$os-$arch$ext"
  CGO_ENABLED=0 GOOS=$os GOARCH=$arch go build -trimpath -buildvcs=false -ldflags "$LDFLAGS" -o "$out" ./cmd/s2mapgen
  echo "built $out"
  pack "$os" "$arch" "$out" "$ext"
done

# universal macOS binary (UNIVERSAL=1, needs `lipo`, i.e. a Mac): one archive for Intel and Apple silicon; not part of the CI release
if [ "${UNIVERSAL:-0}" = 1 ] && [ -f dist/bin/s2mapgen-darwin-arm64 ] && [ -f dist/bin/s2mapgen-darwin-amd64 ] && command -v lipo >/dev/null 2>&1; then
  lipo -create -output dist/bin/s2mapgen-darwin-universal dist/bin/s2mapgen-darwin-arm64 dist/bin/s2mapgen-darwin-amd64
  echo "built dist/bin/s2mapgen-darwin-universal"
  pack darwin universal dist/bin/s2mapgen-darwin-universal ""
fi

(cd dist/release && sha256 * > SHA256SUMS && cat SHA256SUMS)
echo "done: dist/release"

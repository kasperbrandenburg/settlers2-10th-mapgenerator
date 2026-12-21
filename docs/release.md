# Release guide and pre-publication checklist

## 1. What a release is
`git tag vX.Y.Z && git push origin vX.Y.Z` triggers `.github/workflows/release.yml`, which on one **Linux** runner (no macOS runner: free tier, see below)
1. runs `go vet`, `go test` (including byte-for-byte parity with the Python oracle), the oracle's full golden check and the arm64 golden test under qemu,
2. builds with `sh app/build.sh` (pure Go, `CGO_ENABLED=0`, `-trimpath`, version/commit/date injected with `-ldflags`),
3. smoke-tests the linux/amd64 binary (`--version`, 12 golden CLI hashes, server + `/api/info`) and checks the archives (six, contents, `SHA256SUMS`),
4. writes the release notes from the matching section of `CHANGELOG.md` plus the download/unsigned-binary notes,
5. creates the GitHub release with all archives and `SHA256SUMS` (a tag with a `-` such as `v0.2.0-rc1` becomes a pre-release).

| Archive | Contents |
|---|---|
| `s2mapgen-X.Y.Z-windows-amd64.zip`, `-windows-arm64.zip` | `s2mapgen.exe`, LICENSE, NOTICE, README.md, CHANGELOG.md |
| `s2mapgen-X.Y.Z-linux-amd64.tar.gz`, `-linux-arm64.tar.gz` | `s2mapgen`, LICENSE, NOTICE, README.md, CHANGELOG.md |
| `s2mapgen-X.Y.Z-darwin-amd64.tar.gz` (Intel), `-darwin-arm64.tar.gz` (Apple silicon) | same; a universal binary (`lipo`, needs a Mac) is only built locally with `UNIVERSAL=1 sh app/build.sh` |
| `SHA256SUMS` | checksums of all archives (`shasum -a 256 -c SHA256SUMS`) |

The Wine/editor automation driver (`tools/winedriver`, needs Go 1.20) is never built or shipped. The Windows binaries use the console subsystem: double-clicking opens a console window that stays open
while the generator runs (a hidden-console build would make `s2mapgen generate` print nothing in a terminal; it is on the roadmap).

**Version numbers:** Semantic Versioning, `0.x` until the settings and the algorithm settle. Bump the generator algorithm (`ALGO`/`Algo`) whenever existing seeds change and say so in the changelog.
**Go policy:** `app/go.mod` says `go 1.22` (language minimum, built and vetted with Go 1.22.12 in CI; the Go 1.22 job builds and runs the golden parity test on Linux; test binaries of Go 1.22 abort on current macOS); releases are built with the current stable Go.

## 2. Local build and verification (done 2026-12-11 on an Apple-silicon Mac)
```
cd app && VERSION=0.1.0-test sh build.sh          # all six targets + archives (+ a universal macOS binary with `UNIVERSAL=1`) + SHA256SUMS in app/dist (git-ignored)
python3 tools/release/golden_cli_check.py app/dist/bin/s2mapgen-darwin-arm64 12
python3 tools/release/golden_cli_check.py app/dist/bin/s2mapgen-darwin-amd64 12 --arch x86_64     # Rosetta
```
Results: every target builds; `file` reports Mach-O arm64 / x86_64 / universal, ELF 64-bit statically linked (amd64, arm64) and PE32+ console executables (amd64, arm64);
`--version` works on arm64, on x86_64 through Rosetta and on the universal binary (built locally); **12 of 12 golden configurations (classic, layouts, rotation, seafaring, harbours, rolls) produce identical SHA-256 hashes
on darwin/arm64 and on darwin/amd64 (Rosetta)**, the same hashes as the Python oracle; the arm64 binary starts the server and `/api/info` answers (version, commit, algo, credit).
**Not runtime-tested here: the Windows and Linux executables** (cross-compiled, same code, static). Test request below.

### Icons and version information (issue #12)
* The artwork is original (a map tile in a hexagon: sea, meadow, mountain, trees); sources `assets/icons/icon.svg` (48 px and up) and `icon-small.svg` (16-32 px). `python3 tools/icons/make_icons.py` renders them with the Python standard library only (a small polygon rasteriser) into `assets/icons/` (PNG 16-512, `s2mapgen.ico`, `s2mapgen.icns`) and the web UI (`favicon.svg`, `favicon-32.png`, `logo-64.png`); `--check` (CI, Python job) fails when the committed files differ from the sources. The generated files are committed so that a plain `go build` and `go test` never need Python.
* Windows: `build.sh` generates the icon and version resource (`@VERSION@` from the tag, company/author name only, no e-mail) into `app/cmd/s2mapgen/resource_windows_<arch>.syso` with `go run github.com/josephspurrier/goversioninfo/cmd/goversioninfo@v1.4.1` (build time only; go.mod untouched; needs network the first time; `WINRES=0` skips it), builds with `CGO_ENABLED=0`, removes the `.syso` again (git-ignored) and runs `tools/release/check_pe_resources.py` on the exe (icon sizes 16-256, company, product, copyright, version). The release workflow checks both Windows executables again. A contributor's plain `go build` simply has no icon.
* macOS: `.icns`; `MAC_APP=1 sh app/build.sh` also packs an experimental `s2mapgen.app` per architecture (unsigned, see #6). Linux: the archives contain `s2mapgen.desktop` and `s2mapgen.png`.
* The scanner allows images only in `docs/images/` (our screenshots), `assets/icons/` and the web folder (icons, 200 KB limit each).

### CI budget (private repository, free tier)
GitHub-hosted minutes of a **private** repository count against the free quota (2000 min/month on the Free plan) with multipliers **Linux 1x, Windows 2x, macOS 10x**; public repositories are free.
`ci.yml` therefore uses Linux for everything, Windows only for pushes to `main` and manual runs (not pull requests), no macOS runner, path filters (docs-only changes run nothing),
`concurrency` (a newer push cancels the older run), the Go build cache, `go test -short` on pushes (the full suites: *Actions → CI → Run workflow*, and always in the release workflow)
and a parallel `--quick` Python golden check (maps up to 125x125). arm64 determinism (Go may fuse multiply-add on arm64) is covered by running the arm64 golden test under `qemu-aarch64` on Linux.
Cross-OS identity is therefore checked by golden hashes on Linux amd64, Linux arm64 (emulated) and Windows in CI, and on macOS arm64 + amd64 (Rosetta) locally by the maintainer.
Measured (first green run, 2026-12-11): Linux job 4.1 min, Python oracle 4.0 min, Windows 0.7 min (x2), Go-minimum 0.3 min; billed per job rounded up, about **13 minute-equivalents per push to `main`**
(pull requests skip Windows: about 11), i.e. roughly 150 pushes per month inside 2000 minutes. Before the restructuring a push cost about 10 (macOS) + 3 (Windows x2) + ~9 (Linux jobs) = 22+ and the macOS job waited ten minutes for a runner.
Roadmap: once the repository is public (free runners) a macOS job (full suite, instance-file/open-browser paths, `lipo` universal binary) can be added.

### Before tagging: local macOS verification (the maintainer's Mac)
```
cd app && VERSION=X.Y.Z-test UNIVERSAL=1 sh build.sh
python3 ../tools/release/golden_cli_check.py dist/bin/s2mapgen-darwin-arm64 12
python3 ../tools/release/golden_cli_check.py dist/bin/s2mapgen-darwin-amd64 12 --arch x86_64     # Rosetta
dist/bin/s2mapgen-darwin-arm64 --version; dist/bin/s2mapgen-darwin-arm64 --no-browser --port 18998 &   # then: curl http://127.0.0.1:18998/api/info ; kill %1
```

## 3. Unsigned binaries (documented, signing later)
* **macOS Gatekeeper:** downloaded binaries are quarantined. Right-click → Open, or `xattr -d com.apple.quarantine ./s2mapgen`. Roadmap: Apple Developer ID signing + `notarytool` notarisation in the release workflow.
* **Windows SmartScreen / Mark of the Web (issue #13):** the Windows archive carries `README_FIRST.txt` with the unblock steps (zip → Properties → Unblock before unpacking, or `Unblock-File`); options and recommendation (SignPath Foundation after the repo is public, then winget/Scoop; Azure Artifact Signing or an OV certificate as fallbacks): [`windows-smartscreen.md`](windows-smartscreen.md). Implementation: issue #16.
* **Linux:** `chmod +x s2mapgen` if the archive tool dropped the executable bit.
* Users can always verify `SHA256SUMS` or build from source.

## 4. Windows (and Linux) test request
Files (made with the same build script, version label `0.1.0-test`): `~/Documents/s2-experiments/app/dist/s2mapgen-0.1.0-test-windows-amd64.zip` (+ `SHA256SUMS`, `s2mapgen-0.1.0-test-linux-amd64.tar.gz`).
Copy the zip to the Windows PC (USB stick, network share, or the LAN demo page) and check:
1. Unzip; verify the checksum (`certutil -hashfile s2mapgen-0.1.0-test-windows-amd64.zip SHA256` equals the line in `SHA256SUMS`).
2. Double-click `s2mapgen.exe` → SmartScreen warning (expected: *More info* → *Run anyway*) → a console window and the browser open the generator. Does the page look right (preview, sliders, About at the bottom)?
3. In a terminal: `s2mapgen.exe --version` prints the version, credit and URL; `s2mapgen.exe generate %TEMP%\s2test --seed 1 --preset islands --hash` writes `.s2m` + `.bmp` and prints two hashes.
   Expected output on every platform (algorithm v10): `sha256 s2m da686db8b4154fa040446392d9cff0fa1f3b3fed1df40b0c641a17112c6e93aa` and `sha256 bmp 77124a545d06b5275a1348153e3fc501dbedf335ddf97c4bf93a8d4e9f0e4b61`
   (more thoroughly: `python3 tools/release/golden_cli_check.py s2mapgen.exe` where Python is installed).
4. In the UI choose a layout, press **Export map** (it writes to `Documents\S2\maps`) and also try **Download**: do both files appear, does the game list the map, does it start, does the thumbnail show?
5. Close the browser tab: the program should exit by itself after about a minute; **Quit** exits immediately.
6. Optional: antivirus complaints, Windows on ARM (`windows-arm64`), a Linux box (`linux-amd64`: `tar xzf`, run, same checks).
Report: OS version, what worked, what did not (text of any error).

## 4b. Issue → pull request → merge → release
**Cut-over:** the history up to public commit `1bbfc31` was committed straight to `main` (a few squashed commits, no PRs; no fake PRs were made for it). From after `1bbfc31` everything is PR-based (issue #14).

**Per improvement**
1. Open an issue (title, problem in the reporter's words, acceptance criteria, labels, milestone of the release it should ship in).
2. Private repository: `git switch -c issue-N-<slug> main`, work, commit with `refs #N`.
3. `tools/release/publish_pr.sh N [--title T] [--body-file F]` (needs `gh` logged in as `kasperbrandenburg`): sanitises and scans the tree of the branch, creates **one commit** `issue-N-<slug>` on top of the current public `main` (name-only identity, empty e-mail), pushes the branch and opens the PR with the issue's labels and milestone and `Closes #N` (`--dry-run` stops before pushing). The commit message lists the private commit subjects, so `refs #N` survives. Re-running it after more commits or a rebase force-updates the branch and PR (only that branch).
4. CI runs on the PR (Linux; Windows only on `main` pushes). It must be green. Fill in "How it was verified" honestly.
5. **The owner merges** (squash only; the head branch is deleted automatically; the issue closes via `Closes #N`). Then comment on the issue what was verified (unit tests / editor / in-game) and what was not; keep it open if the acceptance criteria are not all met (use `refs`, not `Closes`, in that case).
6. `tools/release/publish_pr.sh --sync`: the private `main` fast-forwards to the commit recorded in `tools/release/PRIVATE_COMMIT` of the public `main`; rebase other open issue branches onto it and re-run `publish_pr.sh` for them.

**Sync rule (two repositories).** The public `main` is the source of truth for what is published. Each public commit carries `tools/release/PRIVATE_COMMIT`, the private commit its tree was exported from (the baseline; the cut-over baseline is `20d9949d62b1`). A PR commit is the sanitised tree of the private branch on top of public `main`, so its diff is exactly the change since the baseline. The script refuses a branch that does not contain the baseline (another PR was merged first): run `--sync`, rebase, publish again. Several issues in flight therefore work as long as each branch is rebased after another one is merged. Never change the public repository directly (not on GitHub, not in the clone): the next export would overwrite it. Contributors from outside open ordinary PRs; the maintainer brings them into the private repository first.

**Releases bundle PRs.** Every issue and PR has a milestone = the release it ships in (`v0.1.0`, `v0.2.0`, ...). `.github/release.yml` groups merged PRs by label (enhancement, bug, fairness, harbours, ui, release, docs, other; `skip-changelog` excludes). The release workflow writes the notes as GitHub's generated list of merged PRs since the previous tag (release candidates: since the previous tag; a final release: since the last final release) plus the `CHANGELOG.md` section. Preview before tagging: `gh api -X POST repos/kasperbrandenburg/settlers2-10th-mapgenerator/releases/generate-notes -f tag_name=vX.Y.Z-rc.N -f target_commitish=main --jq .body`.

**Release checklist (every release):** all milestone PRs merged, milestone issues closed or moved to the next milestone with a comment · CHANGELOG section written (PR/issue numbers) · CI green on `main` · local macOS verification (§2) · notes preview looks right · tag (`git tag -a vX.Y.Z -m "s2mapgen X.Y.Z"` and push; a tag with `-` is a pre-release) · release workflow green, assets and `SHA256SUMS` checked · milestone closed.

**Repository settings** (via `gh repo edit`): squash merge only, head branches deleted on merge, no branch protection and no required reviews (solo maintainer; CI is checked by hand before merging).

## 5. Publication history (2026-12-11 to 2026-12-14)
The repository was pushed **private** on 2026-12-11 ("make it public once we have something good"), with the first CI runs and the pre-releases `v0.1.0-rc.1`/`rc.2` as tests of the release pipeline. `v0.1.0` (2026-12-12) was released while private; it showed a broken header logo on the owner's Windows Server 2025 / Edge machine (#23) and was **withdrawn**: its release and tag were deleted, together with the rc releases and tags, before `v0.1.1` was tagged (so the generated notes list every merged PR). **`v0.1.1`** (2026-12-14, commit `f65e5c9`) is the first public release: tagged and verified while private (release workflow green, not a pre-release, 6 archives + `SHA256SUMS`, checksums match, darwin-arm64 `--version` 0.1.1 and 12/12 golden hashes, Windows exe PE check, page and logo from the built binary), then the repository was made public:
`gh repo edit kasperbrandenburg/settlers2-10th-mapgenerator --visibility public --accept-visibility-change-consequences` (use `env -u GH_TOKEN -u GITHUB_TOKEN gh` inside the Copilot app). Before the flip: `scan_public.py <public clone> --git`, a scan of all issue/PR/comment/release texts for personal paths and e-mail addresses (only GitHub noreply addresses appear), settings check (squash only, branches auto-deleted, issues on, description/topics). After: unauthenticated checks of the repository page, README, release page and assets (checksum), issue templates, CI badge and community profile.
**`v0.2.0`** (2026-12-21, commit `d2e5688`, **published**): algorithm v12 (free layout for 2-3 players, far start positions, working mountain sliders, island mountains with ore) = PRs #31 (issues #28, #29, #32) and the release-preparation PR (#33); all remaining open issues were moved to the milestone `v0.3.0`. Release workflow green (not a pre-release, Latest, 6 archives + `SHA256SUMS`); verified as an unauthenticated viewer: all checksums match, darwin-arm64 `--version` 0.2.0 with 12/12 golden CLI hashes of the v12 set, Windows exe PE check (icon, version info 0.2.0), `README_FIRST.txt` in the Windows zip, the built server serves the page and `/api/info` (algo v12). Milestone v0.2.0 closed; the remaining open issues are in `v0.3.0`. Still to test by the owner: the Windows exe once more on the Windows Server (logo, export, one generated map).
Next steps: SignPath Foundation application and winget/Scoop (#16, the owner decides when to apply), macOS CI and the universal binary now that runners are free (#5), in-game tests (#3).

For a release candidate use `git tag -a vX.Y.Z-rc.N` (a tag with `-` is a pre-release); to preview the notes before tagging use the `generate-notes` command of section 4b. While the repository is private, release assets are visible only to the owner (`gh release download`).

## 6. Pre-publication checklist (first release, all done)
| # | Item | Status |
|---|---|---|
| 1 | Publication audit (`docs/publication-audit.md`), decisions recorded | ✅ |
| 2 | No game assets, maps, screenshots of game content, binaries, personal paths or e-mail addresses (`tools/release/scan_public.py`, tree + history) | ✅ scan passes on the public clone |
| 3 | LICENSE (Apache-2.0, GitHub's text), NOTICE (name only), README with disclaimer and credits | ✅ |
| 4 | CONTRIBUTING, SECURITY, CODE_OF_CONDUCT, issue templates, CHANGELOG 0.1.0 | ✅ |
| 5 | UI About box + `--version` | ✅ |
| 6 | CI and release workflows | ✅ both ran on GitHub (CI green; release rc.1 and rc.2 published; the notes-from-PRs and PE-check steps run for the first time with v0.1.0) |
| 7 | Release build verified locally (darwin runs, golden parity arm64 + amd64, file types of windows/linux) | ✅ |
| 8 | Windows/Linux binaries runtime-tested | ✅ Windows: the owner ran it on their Windows PC (starts, UI, export, icon) and reports the test as done 2026-12-12; ⏳ Linux and Windows on ARM untested |
| 9 | Private history backed up as a git bundle outside both repositories | ✅ `~/Documents/s2-experiments/backup/` |
| 10 | GitHub settings: *Settings → Emails*: **Keep my email addresses private** and **Block command line pushes that expose my email** | ✅ owner, 2026-12-11 |
| 11 | Force-push of the clean history (replaces GitHub's initial commit) | ✅ 2026-12-11 (single commit, name-only identity); since then pull requests with squash merges |
| 12 | Check the first CI run is green (Actions tab); fix and push if not | ✅ 2026-12-11: first runs failed (actions/checkout@v4 cannot fetch from the SHA-256 repository → v6; the exporter had rewritten the scanner's own regex → fixed), then green; pre-release `v0.1.0-rc.1` published by the release workflow (6 archives + `SHA256SUMS`, darwin-arm64 archive downloaded, checksum and 12/12 golden CLI hashes verified) |
| 13 | Tag (while still private), watch the release workflow, test a downloaded archive; then make the repository public | ✅ v0.1.1 tagged 2026-12-14, repository made public the same day |
| 14 | Repository description/topics, issues on, squash merge only, branches auto-deleted | ✅ (no branch protection, no Discussions, no Dependabot yet) |

### Exact commands
```
# 0. once: GitHub → Settings → Emails: tick "Keep my email addresses private" and "Block command line pushes that expose my email"

# 1. first publication: replace GitHub's initial commit with the clean single commit (the export script already built it locally)
cd ~/git/personal/settlers2-10th-mapgenerator
git log --format='%h author=[%an <%ae>] committer=[%cn <%ce>] %s'     # expect: Kasper Brandenburg <> twice, one commit
git push --force-with-lease origin main

# 2. wait for the CI run on GitHub (Actions tab) and check that it is green, then release:
git tag -a v0.1.0 -m "s2mapgen 0.1.0"          # identity: the repo-local config (name only, empty e-mail) applies
git push origin v0.1.0
#    → release.yml tests, builds, writes the notes from CHANGELOG.md and publishes the release with the archives and SHA256SUMS
```
If GitHub rejects the empty e-mail (`<>`), tell the maintainer: the fallback is the noreply form `<id>+kasperbrandenburg@users.noreply.github.com` (needs your numeric GitHub user id) and the export is repeated.

### Later updates (development stays in the private repository)
Use the pull-request flow of section 4b (`tools/release/publish_pr.sh N`). `tools/release/export_public.sh` (a direct commit onto public `main`, and writes `PRIVATE_COMMIT` too) is only for emergencies.
`tools/release/export_public.sh --first` is only for the very first publication (it replaces the public history).

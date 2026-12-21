# 0021 Browser UI only; no native window shell

Status: accepted 2026-12-21 (issue #4, closed as not planned; owner decision).

**Context.** The app is a single Go binary that serves an embedded web UI on `127.0.0.1` and opens the default browser (ADR 0011). A native window (system WebView / Wails, Fyne, Gio) was on the roadmap as an option (issue #4, `docs/app-design.md` §9). The owner: "I've made the decision to not invest in a NativeUI as suggested in Issue #4, lets close that as a No with it being an active decision".

**Decision.** The browser UI stays the product. No native-window shell is planned or built.

**Why.** Requirement R1 asks for one dependency-free, cross-platform executable per OS (`CGO_ENABLED=0`, all six targets cross-compiled in seconds). A native shell needs cgo or per-OS toolchains and runtimes (WebView2 on Windows, WebKitGTK on Linux), which means per-OS builds, bigger binaries, more CI work and more ways to fail on users' machines; the browser is already available everywhere and renders the sliders and the canvas preview well.

**Consequences.** The app keeps opening the default browser; the single-instance port file, heartbeat with idle exit (60 s), the Quit button and the `--no-browser`/LAN options stay the way to manage the process. Packaging stays "one archive per OS/arch" (signing and winget/Scoop: #16). `docs/app-design.md` no longer lists a native window as a roadmap item. The decision may be revisited if a contributor offers an optional shell that keeps the pure-Go single binary.

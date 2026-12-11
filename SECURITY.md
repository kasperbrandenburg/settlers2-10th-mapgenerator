# Security policy

## What this program does on your computer
* The generator starts a small **local web server** that only listens on `127.0.0.1` (your own computer) on a random free port and opens your browser. It exits when the page is closed.
* It writes map files (`.s2m`, `.bmp`, a fairness report) to the folder you choose (default `Documents/S2/maps`). It makes no network connections of its own and sends no data anywhere.

## LAN mode has no authentication
`s2mapgen --lan` additionally listens on all network interfaces so that another computer on your home network can use the generator in its browser. **It has no login or encryption.**
Only use it on trusted private networks, never on public Wi-Fi or an internet-facing machine. In LAN mode remote users can generate and download maps; they cannot export to
the host's disk or shut the program down, and the host's folder paths are not revealed. Requests from other websites (cross-origin POSTs) are refused. Stop the program when you are done.

## Binaries
Release binaries are not code-signed or notarised yet; verify downloads with `SHA256SUMS` from the release page, and build from source if you prefer.

## Reporting a vulnerability
Please report security problems privately through GitHub's **"Report a vulnerability"** (Security tab of the repository), not in a public issue. Include the version
(`s2mapgen --version`), what you did and what happened. This is a hobby project; expect a reply within a couple of weeks.

## What and why
<!-- One or two sentences: what changes for the user, and why. -->

Closes #ISSUE

## How it was verified
Say honestly what was done and what was not.
- [ ] Unit tests (`cd app && go test ./...`, `python3 tools/s2m_golden.py`)
- [ ] Original map editor (Map Validation 0 items, Statistics, re-save): yes / no / not applicable
- [ ] Played in the game: yes / no / not applicable

## Checklist
- [ ] `python3 tools/release/scan_public.py .` is OK (no game assets, maps, personal paths or e-mail addresses)
- [ ] Goldens regenerated and the algorithm version bumped, if existing seeds change
- [ ] Docs and `CHANGELOG.md` updated (mention the issue/PR number)
- [ ] Labels and milestone match the issue

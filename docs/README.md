# Documentation index — Settlers II 10th Anniversary map generator

> **New agent? Read [`../AGENTS.md`](../AGENTS.md), then [`handoff.md`](handoff.md).**

## Where to start
| You are … | Read |
|---|---|
| a **player** who wants maps | the root [`README.md`](../README.md) (download, quick start); the sliders explain themselves, [`layout-design.md`](layout-design.md) and [`rules/harbours.md`](rules/harbours.md) describe layouts and harbours |
| a **contributor** | [`../CONTRIBUTING.md`](../CONTRIBUTING.md), then [`rules/`](rules/README.md) (verified facts), [`decisions/`](decisions/README.md) (why), [`release.md`](release.md) |
| a **researcher** of the file format | [`rules/`](rules/README.md) first (`s2m-container`, `payload-layout`, `grid-state-flags`, `harbours`, …), then [`experiments/log.md`](experiments/log.md); the numbered notes `00`–`17` are the original research narrative (the author's working notes, kept for the record; they mention the author's test setup, a Mac with Wine) |
| checking the **publication** | [`publication-audit.md`](publication-audit.md) |
| a **Windows user** seeing the SmartScreen warning | [`windows-smartscreen.md`](windows-smartscreen.md) |

Everything in `docs/` marks its confidence: ✅ verified by us against real files, the game's editor or the game; 📖 from a named source; ❓ hypothesis. Research notes talk about "the user" — the project owner who ran the game and editor tests.

## Structure (since 2026-11-27, decision 0005)
| Path | Purpose |
|---|---|
| [`../AGENTS.md`](../AGENTS.md) | Entry point: goal, requirements, status, facts, conventions, environment, user protocol, roadmap |
| [`handoff.md`](handoff.md) | Current state, next 3 actions, how to resume |
| [`rules/`](rules/README.md) | **One file per verified rule** (evidence, status, implementation, guard, open points) |
| [`experiments/`](experiments/README.md) | Chronological experiment log + entry template |
| [`decisions/`](decisions/README.md) | ADR-style decisions (route A/B, Go, milestones, …) |
| [`dead-ends.md`](dead-ends.md) · [`open-questions.md`](open-questions.md) · [`glossary.md`](glossary.md) · [`data-layout.md`](data-layout.md) | Cross-cutting references |
| `00`–`17` numbered docs (below) | **Evidence archive** — the original narrative research notes; kept intact |

### Mapping: old numbered docs → where the current truth lives
| Old doc | Current home |
|---|---|
| `00` summary | `AGENTS.md` (status/roadmap), `handoff.md` |
| `01` editions | `glossary.md`, `AGENTS.md` |
| `02` SWD format, `10` sample analysis | archive (Route A dead; SWD still useful for RttR) — `decisions/0001` |
| `03` s2m format | `rules/s2m-container.md`, `rules/payload-layout.md` |
| `04` in-game generators, `05` tools/projects, `06` design, `09` sources | still current as background (archive); stack decision → `decisions/0003` |
| `07` dead ends | `dead-ends.md` (curated) + `07` (full) |
| `08` open questions | `open-questions.md` (current) + `08` (history) |
| `11` requirements | `AGENTS.md` §Requirements (full table stays in `11`) |
| `12` inspection checklist, `13` install findings | `data-layout.md`, `rules/editor-behaviour.md` |
| `14` user guide | `AGENTS.md` §User-in-the-loop (+ `14` for the Part 1–7 guide) |
| `15` first editor results | `experiments/log.md` E-A-1…E-B-1, `decisions/0001` |
| `16` Route B plan/results | `rules/*`, `experiments/log.md` E-RB-*, `decisions/0002/0004` |
| `17` M1 generator, probes | `rules/building-sites.md`, `rules/generator-constraints.md`, `rules/start-positions.md`, `experiments/log.md` E-M1-* (§17.9 = v3) |

---

# Research index — Settlers II 10th Anniversary map generator

Initial research phase, started 2026-11-26. Everything here is written so that a later reader can tell
**what was verified**, **what was only read in a source**, and **what is an assumption**.

Legend used in every file:

| Tag | Meaning |
|---|---|
| ✅ **Verified** | Checked by us against a real file or real source code in this session |
| 📖 **Sourced** | Taken from a named external source; not independently verified |
| ❓ **Assumption / unknown** | Our inference, or simply not known yet |

## Read this first

[`00-summary-and-conclusions.md`](00-summary-and-conclusions.md) — one-page conclusions, recommended direction.

**The single most important finding:** "The Settlers II 10th Anniversary" (2006) is a *3D remake* with its own
(`.s2m`) map format. The well-documented `.SWD/.WLD` format belongs to the 1996 original / Gold Edition
(and Return to the Roots). They are different games, but the remake's map editor can **import** original
maps — which is probably our bridge. See [`01`](01-games-and-editions.md) and [`03`](03-s2dng-s2m-format.md).

## Files

| File | Topic |
|---|---|
| [`00-summary-and-conclusions.md`](00-summary-and-conclusions.md) | Conclusions, recommended direction, next steps |
| [`01-games-and-editions.md`](01-games-and-editions.md) | Which "Settlers 2" is which; what is installed on this machine |
| [`02-swd-wld-format.md`](02-swd-wld-format.md) | Byte-level `.SWD/.WLD` format (original game + RttR), verified against a real file |
| [`03-s2dng-s2m-format.md`](03-s2dng-s2m-format.md) | What is known about the 10th Anniversary `.s2m` format |
| [`04-ingame-generators.md`](04-ingame-generators.md) | The 10th Anniversary/Vikings generator, plus RttR's and settlers2.net's generators |
| [`05-existing-tools-and-projects.md`](05-existing-tools-and-projects.md) | Open-source projects, licences, what is reusable |
| [`06-design-options-and-recommendation.md`](06-design-options-and-recommendation.md) | Stack, algorithms, playability constraints, validation, testing |
| [`07-dead-ends-and-rejected.md`](07-dead-ends-and-rejected.md) | Dead ends, misleading results, rejected approaches |
| [`08-open-questions.md`](08-open-questions.md) | Questions for the user and unresolved technical unknowns |
| [`09-sources.md`](09-sources.md) | All URLs consulted, with licence notes |
| [`10-sample-analysis.md`](10-sample-analysis.md) | Byte-level analysis of the sample map found on this machine |
| [`11-requirements.md`](11-requirements.md) | Requirements (user-given and proposed), incl. **R1: cross-platform executable** |
| [`13-install-findings.md`](13-install-findings.md) | **Verified findings from the installed GOG game** (editor + generator dialog present, `.s2m` container verified, Wine input issue) |
| [`15-first-editor-results.md`](15-first-editor-results.md) | **First editor results:** SWD import crash analysis, `.s2m` re-save comparison, editor Statistics reference metrics |
| [`17-m1-generator.md`](17-m1-generator.md) | **M1:** first generated 125×125 2-player `.s2m` (tool, design, risks, user steps) |
| [`16-route-b-plan.md`](16-route-b-plan.md) | **Route B (write `.s2m`)**: verified payload layout, tools, prioritised experiments, user steps |
| [`14-user-experiment-guide.md`](14-user-experiment-guide.md) | **Step-by-step for the user**: editor start-up, SWD import test, generator controls, determinism check, where to save files |
| [`12-game-inspection-checklist.md`](12-game-inspection-checklist.md) | What to inspect once the GOG game is installed (Porting Kit, M5 Mac) |

## Other things in the repo

- [`tools/swd_inspect.py`](../tools/swd_inspect.py) — read-only SWD/WLD parser/summariser (stdlib only).
- [`tools/s2m_probe.py`](../tools/s2m_probe.py) — builds a flat probe map with isolated test features to calibrate the editor's start-position placement check.
- [`tools/s2m_gen.py`](../tools/s2m_gen.py) — **M1 prototype generator** (125×125, 2 players, seeded, symmetric; rewrites a shipped 125×125 template).
- [`tools/s2m_derive.py`](../tools/s2m_derive.py) — exact derivations of the water and coastal grid-state flags (hex geometry; 0 mismatches on 408,825 shipped-map cells).
- [`tools/s2m_layout.py`](../tools/s2m_layout.py) / [`tools/s2m_patch.py`](../tools/s2m_patch.py) — payload layout parser (25/37 maps tile exactly) and template-and-patch writer for `.s2m` (route B); `s2m_container.py` also encodes.
- [`tools/swd_variant.py`](../tools/swd_variant.py) — makes minimally modified *copies* of an SWD (player count, terrain id) for import-crash bisection.
- [`tools/s2m_container.py`](../tools/s2m_container.py) — read-only decoder of the 10th Anniversary `.s2m` container (verified on all 36 shipped maps).
- [`samples/`](../samples) — the one real sample map found locally (generated by settlers2.net).

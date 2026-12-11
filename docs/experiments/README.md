# Experiments

[`log.md`](log.md) is the chronological record of everything we tried with real files or the real editor (and offline analyses that decided something).
**Add an entry for every new experiment** *before* asking the user to run it (status `planned`), then complete it with the result.

## Entry template
```
### E-<series>-<n> — <short title>   (date, status: planned | done | inconclusive | superseded)
- **Question:** what do we want to know?
- **Method:** files used / tools run / what the user does (numbered task file, where it lives).
- **Files:** local paths (outside git) and tool/commit that produced them.
- **Result:** exact numbers / observations (✅ verified, ❓ unclear).
- **Conclusion:** which rule file / decision it updates.
```
Series: `E-00` setup · `E-A` route A (SWD) · `E-B` baseline · `E-RB` route B patch tests · `E-M1` M1 generator and probes.
Local experiment files live in `~/Documents/s2-experiments/` (see [`../data-layout.md`](../data-layout.md)); never commit them.

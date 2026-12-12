# Windows SmartScreen and the unsigned download

Issue #13. Status of the facts below: 📖 = from the named public source (checked 2026-12-12), ✅ = observed by the project owner, ❓ = expectation not tested.

## What users see and why
✅ The project owner downloaded the Windows zip and got Microsoft Defender SmartScreen's "Windows protected your PC", and had to unblock the file or choose "Run anyway".
Two things come together:
* **Mark of the Web.** Browsers tag downloaded files with an alternate data stream (`Zone.Identifier`, Internet zone). Windows then asks before running them. Files extracted from a *blocked* zip inherit the flag.
* **No signature, no reputation.** `s2mapgen.exe` is not Authenticode-signed and has no download history, so SmartScreen has nothing that vouches for it. 📖 Even a signed file shows warnings until reputation has built up (see below).

## What to do as a user
1. Download the zip from the project's Releases page and check it against `SHA256SUMS` (PowerShell: `Get-FileHash .\<file>.zip -Algorithm SHA256`).
2. **Unblock the zip before unpacking:** right-click the zip → *Properties* → tick **Unblock** → OK, then unpack. Already unpacked: `Unblock-File .\s2mapgen.exe` in PowerShell.
3. Or, when the blue window appears: **More info → Run anyway**.

The Windows archive contains these steps as `README_FIRST.txt`; the README and the release notes repeat them. Administrator rights are not needed.

## Options to reduce the friction
| Route | Cost | Prerequisites | Effect on the warning | Fit |
|---|---|---|---|---|
| **Documented workaround** (above) | free | none | none, but users know what to do | done (this issue) |
| **SignPath Foundation** (free OSS signing, OV-level certificate on the foundation's HSM, GitHub Actions integration) 📖 | free | OSI-approved licence without commercial dual licensing, no proprietary components, project already released and actively maintained, **public repository**, MFA for all team members, artifacts built from source in CI, **manual approval of every release**, application at signpath.org | signed with a trusted publisher; **reputation still builds over time** | **best fit**: Apache-2.0, GitHub Actions release workflow, solo maintainer |
| **Azure Artifact Signing** (formerly Trusted Signing) 📖 | about $9.99/month | identity validation; organisations in USA, Canada, EU, UK; **individuals only in USA and Canada** | signed; reputation builds over time, no instant trust | fallback if the owner's country/organisation qualifies |
| **OV certificate** from a CA 📖 | $150–300/year | identity validation, hardware token or cloud HSM (CA/B Forum rule since 2023) | same as above | fallback |
| **EV certificate** 📖 | $400+/year | stricter validation | since 2024 *no* instant SmartScreen bypass | not worth it for SmartScreen |
| **Microsoft Store (MSIX)** 📖 | free signing by Microsoft | developer account, MSIX packaging, certification | no warning | poor fit: a console program that opens a browser UI |
| **winget** manifest (portable zip) 📖 | free | public GitHub release URL, `InstallerSha256` of the zip, submission to `microsoft/winget-pkgs` | winget downloads and verifies the hash ❓ the installed exe is then not Mark-of-the-Web-tagged | good after the repo is public; reviewers may still flag unsigned binaries ❓ |
| **Scoop** bucket entry | free | public release URL and hash in a manifest | Scoop downloads and verifies the hash ❓ no Mark of the Web | good, trivial to add |
| **Installer (MSI/MSIX)** | free to build | signing to avoid a different warning | no gain without signing | no |
| **Reputation** over releases 📖 | free | a consistent signing identity; downloads | warnings fade, not instantly | only works together with signing |

## Recommendation
1. **Now (v0.1.0):** the documented workaround, `README_FIRST.txt` in the Windows archive, the README paragraph and the release-notes text (this PR).
2. **After the repository is public (owner's decision):** apply to **SignPath Foundation**; sign both Windows archives in the release workflow with approval per release (issue #16). It is free, fits the project's licence and build setup, and builds publisher reputation over successive releases.
3. **Then** publish a **winget** manifest and a **Scoop** bucket entry (issue #16): package managers verify the hash and avoid the browser's Mark of the Web.
4. **Fallbacks** if SignPath does not accept the project: Azure Artifact Signing when the owner's country or an organisation qualifies, otherwise an OV certificate. Do not buy EV.
5. Expect a period with warnings even after signing; do not promise "no warning".

SignPath and winget both need the repository to be public. macOS needs the same idea in its own form: Developer ID signing plus notarization (issue #6).

## Sources
* Microsoft Learn, *Code signing options for Windows app developers*: <https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/code-signing-options>
* SignPath Foundation terms: <https://github.com/SignPath/fdn-website/blob/main/docs/terms.md>; application at <https://signpath.org>
* winget manifest schema (installer hash): <https://github.com/microsoft/winget-pkgs/tree/master/doc/manifest/schema>

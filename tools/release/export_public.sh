#!/bin/sh
# Publishes the private working repository to the public one, repeatably and safely. NEVER pushes.
#
#   tools/release/export_public.sh --first [PUBLIC_DIR]    first publication: ONE new squashed commit replaces the public history
#                                                          (afterwards: `git push --force-with-lease origin main`, done by the owner)
#   tools/release/export_public.sh [PUBLIC_DIR]            later updates: one new commit on top of the public history
#
# What it does: exports the committed HEAD of this repository (git archive, so untracked and ignored files can never leak), removes what must not be
# public (app/dist, data/, third-party samples), rewrites personal home paths to "~", scans the result with tools/release/scan_public.py
# (paths, e-mail addresses, game/map files, big files, tokens), puts the tree into PUBLIC_DIR and commits it with the name-only identity
# "Kasper Brandenburg <>" (no e-mail). The identity is forced through environment variables AND repo-local git config, because the global
# configuration of this computer would otherwise supply a personal or work address. Afterwards it scans the public repository including its history.
# Since the cut-over to pull requests (docs/release.md 4b) the normal way to publish is tools/release/publish_pr.sh; this script is for the first
# publication and emergencies (it commits straight onto main).
set -eu

IDENTITY_NAME="Kasper Brandenburg"
SRC="$(cd "$(dirname "$0")/../.." && pwd)"
FIRST=0
if [ "${1:-}" = "--first" ]; then FIRST=1; shift; fi
PUB="${1:-$HOME/git/personal/settlers2-10th-mapgenerator}"
EXPECT_REMOTE="kasperbrandenburg/settlers2-10th-mapgenerator"

[ -d "$PUB/.git" ] || { echo "error: $PUB is not a git clone" >&2; exit 2; }
case "$(git -C "$PUB" remote get-url origin 2>/dev/null || true)" in
  *"$EXPECT_REMOTE"*) ;;
  *) echo "error: origin of $PUB is not $EXPECT_REMOTE" >&2; exit 2 ;;
esac
if [ -n "$(git -C "$SRC" status --porcelain)" ]; then
  echo "error: the private repository has uncommitted changes; commit first (only committed files are exported)" >&2; exit 2
fi
REV="$(git -C "$SRC" rev-parse --short=12 HEAD)"

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
# 1-3. archive, remove what must not be public, rewrite personal paths, scan (shared with publish_pr.sh)
sh "$SRC/tools/release/sanitise_tree.sh" HEAD "$TMP"
FULL_REV="$(git -C "$SRC" rev-parse HEAD)"
echo "$FULL_REV" > "$TMP/tools/release/PRIVATE_COMMIT"   # baseline for the pull-request flow (docs/release.md section 4b)

# 4. identity: repo-local config + environment (the global/includeIf configuration of this computer must never be used)
git -C "$PUB" config user.name "$IDENTITY_NAME"
git -C "$PUB" config user.email ""
export GIT_AUTHOR_NAME="$IDENTITY_NAME" GIT_AUTHOR_EMAIL="" GIT_COMMITTER_NAME="$IDENTITY_NAME" GIT_COMMITTER_EMAIL=""

# 5. keep GitHub's own LICENSE text (canonical Apache-2.0) if the public repository has one
if git -C "$PUB" cat-file -e HEAD:LICENSE 2>/dev/null; then
  git -C "$PUB" show HEAD:LICENSE > "$TMP/LICENSE"
fi

if [ "$FIRST" = 1 ]; then
  git -C "$PUB" checkout -q --orphan "public-first-$$"
  git -C "$PUB" rm -rq --cached . >/dev/null 2>&1 || true
  find "$PUB" -mindepth 1 -maxdepth 1 ! -name .git -exec rm -rf {} +
  cp -R "$TMP"/. "$PUB"/
  git -C "$PUB" add -A
  MSG="Settlers II 10th Anniversary map generator 0.1.0

Fair, symmetric, seeded maps for 2-6 players (.s2m + thumbnail) as a single cross-platform executable
with a local web UI and a headless CLI, a Python reference implementation and the research notes.
See README.md, NOTICE and docs/.

Co-authored-by: Copilot App <223556219+Copilot@users.noreply.github.com>"
  git -C "$PUB" commit -q -m "$MSG"
  git -C "$PUB" branch -D main >/dev/null 2>&1 || true
  git -C "$PUB" branch -m main
else
  git -C "$PUB" checkout -q main
  find "$PUB" -mindepth 1 -maxdepth 1 ! -name .git -exec rm -rf {} +
  cp -R "$TMP"/. "$PUB"/
  git -C "$PUB" add -A
  if git -C "$PUB" diff --cached --quiet; then echo "nothing to publish: the public tree is already up to date"; exit 0; fi
  # the private commit subjects since the previous export, so that issue references ("refs #N") survive the squashing
  PREV="$(git -C "$PUB" log -1 --format=%s main | sed -n 's/^Update from private repository (\([0-9a-f]*\)).*/\1/p')"
  NOTES=""
  if [ -n "$PREV" ] && git -C "$SRC" cat-file -e "$PREV^{commit}" 2>/dev/null; then
    NOTES="$(git -C "$SRC" log --no-merges --format='- %s' "$PREV..HEAD" | grep -v '/Users/' || true)"
  fi
  git -C "$PUB" commit -q -m "Update from private repository ($REV)

$NOTES

Co-authored-by: Copilot App <223556219+Copilot@users.noreply.github.com>"
fi

# 6. scan the public repository itself, history included
python3 "$PUB/tools/release/scan_public.py" "$PUB" --git --identity "$IDENTITY_NAME <>"
echo
git -C "$PUB" log --format='%h  author=[%an <%ae>]  committer=[%cn <%ce>]  %s' | head -5
echo
if [ "$FIRST" = 1 ]; then
  echo "Ready. Review $PUB, then publish (replaces GitHub's initial commit):"
  echo "  cd $PUB && git push --force-with-lease origin main"
else
  echo "Ready. Review $PUB, then:  cd $PUB && git push origin main"
fi

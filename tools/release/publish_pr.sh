#!/bin/sh
# Publishes work from the private working repository as a pull request of the public repository (issue -> PR -> squash merge -> release).
# NEVER pushes to main and never merges. See docs/release.md section 4b.
#
#   tools/release/publish_pr.sh N [--title T] [--slug S] [--body-file F] [--ref REF] [--draft] [--dry-run]
#       N          the GitHub issue the PR belongs to ("Closes #N")
#       --ref      private branch/commit to publish (default: HEAD); it must contain the published baseline (see below)
#       --title    PR title (default: the issue title); the squash-merge commit becomes "<title> (#PR)"
#       --body-file  the PR description (what/why, how it was verified); default: .github/pull_request_template.md with "Closes #N"
#   tools/release/publish_pr.sh --sync
#       after a PR was merged: fast-forward the private main to the commit that the public main was built from, and update the public clone
#
# How the two repositories stay in step: the public main is the source of truth for what is published. Every public commit contains the file
# tools/release/PRIVATE_COMMIT = the private commit its tree was exported from (the baseline). A PR commit is the sanitised tree of REF on top
# of the current public main, so its diff is exactly the change since the baseline. REF must contain the baseline: develop each issue on a
# private branch that starts from the private main (which equals the last merged PR); when another PR was merged first, rebase your branch
# onto the private main (after --sync) and run this script again: it force-updates the PR branch. Two PRs touching the same files therefore
# never conflict silently: the second must be re-exported after the first is merged.
set -eu

REPO="kasperbrandenburg/settlers2-10th-mapgenerator"
IDENTITY_NAME="Kasper Brandenburg"
CUTOVER_BASE="20d9949d62b1"   # private commit that public main 1bbfc31 was exported from (before PRIVATE_COMMIT existed)
SRC="$(cd "$(dirname "$0")/../.." && pwd)"
PUB="${PUBLIC_DIR:-$HOME/git/personal/settlers2-10th-mapgenerator}"
GH="env -u GH_TOKEN -u GITHUB_TOKEN gh"
URL="https://github.com/$REPO.git"

die() { echo "error: $*" >&2; exit 2; }
pubgit() { git -C "$PUB" -c credential.helper= -c "credential.helper=!env -u GH_TOKEN -u GITHUB_TOKEN gh auth git-credential" "$@"; }

[ -d "$PUB/.git" ] || die "$PUB is not a git clone"
if ! $GH auth status -h github.com 2>&1 | grep -B1 "Active account: true" | grep -q "account kasperbrandenburg "; then
  $GH auth switch -h github.com -u kasperbrandenburg >/dev/null 2>&1 || die "gh is not logged in as kasperbrandenburg"
fi
pubgit fetch -q "$URL" "+refs/heads/main:refs/remotes/origin/main"
BASE="$(git -C "$PUB" show origin/main:tools/release/PRIVATE_COMMIT 2>/dev/null || echo "$CUTOVER_BASE")"

if [ "${1:-}" = "--sync" ]; then
  git -C "$SRC" cat-file -e "$BASE^{commit}" 2>/dev/null || die "baseline $BASE is not in the private repository"
  if [ "$(git -C "$SRC" rev-parse --abbrev-ref HEAD)" = main ]; then
    [ -z "$(git -C "$SRC" status --porcelain)" ] || die "private working tree is not clean"
    git -C "$SRC" merge --ff-only "$BASE"
  else
    git -C "$SRC" branch -f main "$BASE" 2>/dev/null || die "cannot move private main to $BASE (not a fast-forward?)"
  fi
  git -C "$PUB" checkout -q main && git -C "$PUB" merge -q --ff-only origin/main
  echo "private main is at $(git -C "$SRC" rev-parse --short=12 main) = the baseline of public main $(git -C "$PUB" rev-parse --short origin/main)"
  echo "rebase open issue branches onto it, then run publish_pr.sh again for them."
  exit 0
fi

N="${1:-}"; [ -n "$N" ] || die "usage: publish_pr.sh N [--title T] [--slug S] [--body-file F] [--ref REF] [--draft] [--dry-run] | --sync"
shift
TITLE=""; SLUG=""; BODYFILE=""; REF=HEAD; DRAFT=""; DRY=0
while [ $# -gt 0 ]; do
  case "$1" in
    --title) TITLE="$2"; shift 2 ;;
    --slug) SLUG="$2"; shift 2 ;;
    --body-file) BODYFILE="$2"; shift 2 ;;
    --ref) REF="$2"; shift 2 ;;
    --draft) DRAFT="--draft"; shift ;;
    --dry-run) DRY=1; shift ;;
    *) die "unknown option $1" ;;
  esac
done
case "$N" in *[!0-9]*) die "N must be an issue number" ;; esac
[ -z "$(git -C "$SRC" status --porcelain)" ] || die "the private repository has uncommitted changes; commit first (only committed files are exported)"

ISSUE_JSON="$($GH issue view "$N" -R "$REPO" --json title,labels,milestone)" || die "issue #$N not found"
[ -n "$TITLE" ] || TITLE="$(printf '%s' "$ISSUE_JSON" | python3 -c 'import json,sys; print(json.load(sys.stdin)["title"])')"
[ -n "$SLUG" ] || SLUG="$(printf '%s' "$TITLE" | tr 'A-Z' 'a-z' | sed 's/[^a-z0-9]\{1,\}/-/g; s/^-//; s/-$//' | cut -c1-40 | sed 's/-$//')"
BRANCH="issue-$N-$SLUG"

REFSHA="$(git -C "$SRC" rev-parse "$REF^{commit}")"
git -C "$SRC" cat-file -e "$BASE^{commit}" 2>/dev/null || die "the published baseline $BASE is not in the private repository"
git -C "$SRC" merge-base --is-ancestor "$BASE" "$REFSHA" || die "$REF does not contain the published baseline $BASE: another change was merged first. Run '$0 --sync', rebase this branch onto the private main, and try again."
DELTA="$(git -C "$SRC" log --no-merges --format='- %s' "$BASE..$REFSHA" | grep -v '/Users/' || true)"
[ -n "$DELTA" ] || die "nothing to publish: $REF has no commits since the baseline $BASE"

TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
sh "$SRC/tools/release/sanitise_tree.sh" "$REFSHA" "$TMP"
echo "$REFSHA" > "$TMP/tools/release/PRIVATE_COMMIT"
git -C "$PUB" show origin/main:LICENSE > "$TMP/LICENSE"

# identity: repo-local config + environment (the global/includeIf configuration of this computer must never be used)
git -C "$PUB" config user.name "$IDENTITY_NAME"; git -C "$PUB" config user.email ""
export GIT_AUTHOR_NAME="$IDENTITY_NAME" GIT_AUTHOR_EMAIL="" GIT_COMMITTER_NAME="$IDENTITY_NAME" GIT_COMMITTER_EMAIL=""

git -C "$PUB" checkout -q -B "$BRANCH" origin/main
find "$PUB" -mindepth 1 -maxdepth 1 ! -name .git -exec rm -rf {} +
cp -R "$TMP"/. "$PUB"/
git -C "$PUB" add -A
git -C "$PUB" diff --cached --quiet && { git -C "$PUB" checkout -q main; die "the exported tree is identical to public main"; }
git -C "$PUB" commit -q -m "$TITLE (refs #$N)

$DELTA

Co-authored-by: Copilot App <223556219+Copilot@users.noreply.github.com>"
python3 "$PUB/tools/release/scan_public.py" "$PUB" --git --identity "$IDENTITY_NAME <>"
git -C "$PUB" log -1 --format='%h  author=[%an <%ae>]  committer=[%cn <%ce>]  %s'
git -C "$PUB" diff --stat origin/main HEAD | tail -5

BODY="$TMP.body"
if [ -n "$BODYFILE" ]; then cp "$BODYFILE" "$BODY"; else sed "s/#ISSUE/#$N/" "$SRC/.github/pull_request_template.md" > "$BODY"; fi
grep -q -i "closes #$N" "$BODY" || printf '\n\nCloses #%s\n' "$N" >> "$BODY"

if [ "$DRY" = 1 ]; then
  echo "dry run: would push $BRANCH and open the PR \"$TITLE\" (Closes #$N)"; git -C "$PUB" checkout -q main; rm -f "$BODY"; exit 0
fi

pubgit push -q "$URL" "+$BRANCH:refs/heads/$BRANCH"
LABELS="$(printf '%s' "$ISSUE_JSON" | python3 -c 'import json,sys; print(",".join(l["name"] for l in json.load(sys.stdin)["labels"]))')"
MILESTONE="$(printf '%s' "$ISSUE_JSON" | python3 -c 'import json,sys; m=json.load(sys.stdin)["milestone"]; print(m["title"] if m else "")')"
EXIST="$($GH pr list -R "$REPO" --head "$BRANCH" --state open --json number -q '.[0].number' || true)"
if [ -n "$EXIST" ]; then
  $GH pr edit "$EXIST" -R "$REPO" --title "$TITLE" --body-file "$BODY" >/dev/null
  echo "updated pull request #$EXIST: https://github.com/$REPO/pull/$EXIST (branch force-updated)"
else
  set -- pr create -R "$REPO" --base main --head "$BRANCH" --title "$TITLE" --body-file "$BODY"
  [ -z "$LABELS" ] || set -- "$@" --label "$LABELS"
  [ -z "$MILESTONE" ] || set -- "$@" --milestone "$MILESTONE"
  [ -z "$DRAFT" ] || set -- "$@" --draft
  $GH "$@"
fi
rm -f "$BODY"
git -C "$PUB" checkout -q main
echo "Private branch published: $REF = $REFSHA. After the owner merges the PR: $0 --sync"

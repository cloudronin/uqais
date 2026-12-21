#!/usr/bin/env bash
# Run the DrivAerML v0.5 round D5H end to end on the Mac, one step at a time.
#
#   bash scripts/run-drivaerml-round.sh            # asks before the paid live round
#   bash scripts/run-drivaerml-round.sh --yes      # does not ask
#   bash scripts/run-drivaerml-round.sh --dry-only # stops after the free dry run
#
# Each step prints its name first and the script stops at the first failure, saying which step failed and what
# to do. Folder: ~/remit-v05 (override with REMIT_HOME), repo ~/remit-v05/uqais, venv ~/remit-v05/.venv, paper
# ~/Downloads/RoyandOberkampf-2011.pdf (override with PAPER). BUILD_CASES_CMD replaces step 5's command, for tests only.
# Steps:
#   1 repo on branch study/drivaerml-remit-v05, matching origin exactly (stops if you have uncommitted changes)
#   2 venv with Python 3.12 or later
#   3 install uqais from this folder (editable, [blind]), scikit-learn, and a uofa that has REMIT
#   4 the paper
#   5 case file and training ranges (downloads two small DrivAerML tables from huggingface.co, SHA-256 checked)
#   6 pre-registration: render the brief, write hashes, commit (skipped if already committed)
#   7 uqais-blind check
#   8 free dry run (old dry-run folder cleared first)
#   9 live round (paid, about $1.50 to $3)
#  10 steps 4 to 7 on the raw REMIT
#  11 commit and push the results
set -uo pipefail

BRANCH="study/drivaerml-remit-v05"
REMIT_HOME="${REMIT_HOME:-$HOME/remit-v05}"
REPO="$REMIT_HOME/uqais"
VENV="$REMIT_HOME/.venv"
PAPER="${PAPER:-$HOME/Downloads/RoyandOberkampf-2011.pdf}"
ROUND="studies/drivaerml/remit-v05/round"
DRY_OUT="${TMPDIR:-/tmp}/dry-drivaerml"
PAPER_TXT="${TMPDIR:-/tmp}/uqais-paper.txt"
ASK=1; DRY_ONLY=0
for a in "$@"; do
  case "$a" in
    --yes) ASK=0 ;;
    --dry-only) DRY_ONLY=1 ;;
    *) echo "unknown option: $a"; exit 2 ;;
  esac
done

STEP=""
step() { STEP="$1"; echo; echo "==== Step $1"; }
fail() { echo; echo "FAILED at step $STEP"; echo "$1"; echo "Nothing after this step ran. Fix it and run the same command again: finished steps are skipped or harmless to repeat."; exit 1; }

step "1 of 11: repo on $BRANCH"
mkdir -p "$REMIT_HOME" || fail "could not make $REMIT_HOME"
if [ ! -d "$REPO/.git" ]; then
  git clone https://github.com/cloudronin/uqais "$REPO" || fail "git clone failed: check your network and GitHub sign-in"
fi
cd "$REPO" || fail "no folder $REPO"
if [ -n "$(git status --porcelain --untracked-files=no)" ]; then
  git status --short --untracked-files=no
  fail "the repo has uncommitted changes (listed above). Commit or stash them, then run again."
fi
git fetch origin || fail "git fetch failed: check your network"
LOCAL_AHEAD=""
if git rev-parse --verify -q "$BRANCH" >/dev/null; then
  LOCAL_AHEAD="$(git rev-list --count "origin/$BRANCH..$BRANCH" 2>/dev/null || echo 0)"
fi
if [ -n "$LOCAL_AHEAD" ] && [ "$LOCAL_AHEAD" != "0" ]; then
  # an earlier run of this script committed the pre-registration or results here; keep them
  git checkout "$BRANCH" || fail "could not check out $BRANCH"
  git pull --rebase origin "$BRANCH" || fail "your local commits on $BRANCH do not rebase onto origin; tell Claude"
  echo "kept $LOCAL_AHEAD local commit(s) from an earlier run"
else
  git checkout -B "$BRANCH" "origin/$BRANCH" || fail "could not check out $BRANCH from origin"
fi
echo "at $(git rev-parse --short HEAD) on $BRANCH"

step "2 of 11: Python 3.12 or later in $VENV"
if [ ! -x "$VENV/bin/python" ]; then
  PY=""
  for c in python3.13 python3.12 python3; do
    if command -v "$c" >/dev/null && "$c" -c 'import sys; sys.exit(sys.version_info < (3, 12))'; then PY="$c"; break; fi
  done
  [ -n "$PY" ] || fail "no Python 3.12 or later found. Install one (for example: brew install python@3.12), then run again."
  "$PY" -m venv "$VENV" || fail "could not make the venv with $PY"
fi
# shellcheck disable=SC1091
source "$VENV/bin/activate" || fail "could not activate $VENV"
python -c 'import sys; sys.exit(sys.version_info < (3, 12))' \
  || fail "the venv's Python is $(python --version 2>&1); delete $VENV and run again to make a new one"
echo "using $(python --version) at $(command -v python)"

step "3 of 11: install uqais, scikit-learn and uofa with REMIT"
python -m pip install -q --upgrade pip >/dev/null 2>&1
# uofa first: the released one with REMIT (0.22.0 or later) if PyPI has it, else uofa's main branch
python -m pip install -q "uofa>=0.22.0" >/dev/null 2>&1 || true
if ! python -c 'import uofa_cli.remit, uofa_cli.expr' 2>/dev/null; then
  if [ -d "$REMIT_HOME/uofa/.git" ]; then
    git -C "$REMIT_HOME/uofa" fetch -q origin && git -C "$REMIT_HOME/uofa" checkout -q main \
      && git -C "$REMIT_HOME/uofa" pull -q --ff-only origin main || fail "could not update $REMIT_HOME/uofa to main"
    python -m pip install -q -e "$REMIT_HOME/uofa" || fail "pip could not install uofa from $REMIT_HOME/uofa"
  else
    python -m pip install -q --force-reinstall "uofa @ git+https://github.com/cloudronin/uofa@main" \
      || fail "pip could not install uofa from GitHub"
  fi
fi
# uqais without its own dependency list, so its uofa pin cannot swap the uofa above for an older one
python -m pip install -q --no-deps -e "$REPO" || fail "pip could not install uqais from $REPO"
python -m pip install -q "scipy>=1.10" "anthropic>=2.23" scikit-learn numpy jsonschema \
  || fail "pip could not install uqais's other packages"
python - <<'EOF' || fail "uqais or uofa does not import from the right place (above)"
import uofa_cli, uofa_cli.remit, uqais, uqais.remit, sklearn
from importlib.metadata import version
print(f"uqais {version('uqais')} from {uqais.__file__}")
print(f"uofa {version('uofa')} from {uofa_cli.__file__} (REMIT: yes)")
import os
if not os.path.realpath(uqais.__file__).startswith(os.path.realpath(os.getcwd()) + os.sep):
    raise SystemExit("uqais is not imported from this repo folder")
EOF

step "4 of 11: the paper"
[ -f "$PAPER" ] || fail "no paper at $PAPER. Put the Roy and Oberkampf PDF there, or run with PAPER=/path/to/it"
command -v pdftotext >/dev/null || fail "pdftotext is missing: brew install poppler, then run again"
uqais-blind paper "$PAPER" --out "$PAPER_TXT" >/dev/null || fail "could not read the paper's text"
echo "ok: $PAPER"

step "5 of 11: case file and training ranges"
${BUILD_CASES_CMD:-python -I studies/drivaerml/remit-v05/build_cases.py} || fail "the case file could not be built (message above)"

step "6 of 11: pre-registration"
D=studies/drivaerml/remit-v05
PREREG_FILES=("$ROUND/owner.json" "$ROUND/prereg.json" "$ROUND/brief.md" "$ROUND/expectations.md" "$D/cases" "$D/reference.remit.json" "$D/training-ranges.json")
if [ -f "$ROUND/brief.md" ] && [ -z "$(git status --porcelain --untracked-files=all -- "${PREREG_FILES[@]}")" ]; then
  echo "already committed at $(git log -1 --format=%h -- "$ROUND/prereg.json"); skipping"
else
  uqais-blind prepare "$ROUND" || fail "prepare failed (message above)"
  git add -- "${PREREG_FILES[@]}" || fail "git add failed"
  git commit -q -m "DrivAerML v0.5 round D5H: case file and pre-registration" -- "${PREREG_FILES[@]}" || fail "git commit failed"
  echo "pre-registration commit $(git rev-parse --short HEAD)"
fi

step "7 of 11: uqais-blind check"
uqais-blind check "$ROUND" --paper-text "$PAPER_TXT" || fail "the check found a problem (listed above under problems). Tell Claude."

step "8 of 11: free dry run"
rm -rf "$DRY_OUT"
uqais-blind round "$ROUND" --paper "$PAPER" --dry-run --out "$DRY_OUT" > "$DRY_OUT.log" 2>&1 \
  || { tail -20 "$DRY_OUT.log"; fail "the dry run failed (last lines above; full log $DRY_OUT.log)"; }
grep -E "^D5H-|REMIT check" "$DRY_OUT.log"
python -I studies/drivaerml/remit-v05/steps4to7.py "$DRY_OUT" --resplits 20 > /dev/null \
  || fail "steps 4 to 7 failed on the dry run's REMIT"
echo "dry run ok: harness, REMIT check and steps 4 to 7 all ran"
[ "$DRY_ONLY" = 1 ] && { echo; echo "Stopped after the dry run (--dry-only)."; exit 0; }

step "9 of 11: live round (paid)"
if [ -d "$ROUND/results/remit" ]; then
  echo "the live round already ran (results in $ROUND/results); skipping"
else
  if [ "$ASK" = 1 ]; then
    read -r -p "Run the live round now? 5 runs plus the scorer, about \$1.50 to \$3 on your API key. [y/N] " ans
    case "$ans" in y|Y|yes) ;; *) echo "Not run. Run the script again when ready."; exit 0 ;; esac
  fi
  uqais-blind round "$ROUND" --paper "$PAPER" || fail "the live round failed (message above). Re-running is safe if it says NOT RUN."
  [ -d "$ROUND/results/remit" ] || fail "the round finished but wrote no REMIT into $ROUND/results. Tell Claude."
fi

step "10 of 11: steps 4 to 7 on the raw REMIT"
python -I studies/drivaerml/remit-v05/steps4to7.py "$ROUND/results" > "$DRY_OUT.steps.log" 2>&1 \
  || { tail -20 "$DRY_OUT.steps.log"; fail "steps 4 to 7 failed on the live REMIT. Tell Claude; the results are still in $ROUND/results."; }
sed -n 3,4p "$DRY_OUT.steps.log"

step "11 of 11: commit and push the results"
git add studies/drivaerml/remit-v05 || fail "git add failed"
if git diff --cached --quiet; then
  echo "nothing new to commit"
else
  git commit -q -m "DrivAerML v0.5 round D5H: results and raw steps 4 to 7" || fail "git commit failed"
fi
git pull -q --rebase origin "$BRANCH" || fail "git pull --rebase failed; tell Claude"
git push -q origin "HEAD:$BRANCH" || fail "git push failed: check your GitHub sign-in"
echo
echo "Done. Pushed $(git rev-parse --short HEAD) to $BRANCH. Tell Claude in the main channel that you pushed."

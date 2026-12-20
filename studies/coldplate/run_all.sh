#!/usr/bin/env bash
# One command for the NAFEMS cold plate run. See README.md in this folder.
#   bash studies/coldplate/run_all.sh
# Optional: COLDPLATE_WORK (default ~/coldplate-nafems), PYTHON (default python3),
#           COLDPLATE_DATA (use data already on disk and skip the download),
#           KEEP_VENV=1 (keep the throwaway environment afterwards).
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORK="${COLDPLATE_WORK:-$HOME/coldplate-nafems}"
PY="${PYTHON:-python3}"
VENV="$WORK/venv"
STAMP="$(date +%Y%m%d-%H%M%S)"
OUT="$WORK/coldplate-run-$STAMP.json"
PROV="$WORK/provenance-$STAMP.json"
DRYAD_URL="https://datadryad.org/api/v2/files/4735404/download"   # ned-009_AIEmulator.zip, Dryad version 439456
PIN="be895711f7c9f02ea1aa7e89b7618d1a3aa8624823375d321ca38020ec24d248"  # studies/splits/coldplate.json universe.sha256
HF_DATASET="UARK-NED3/ColdPlate-CFD-2000sims"

say() { printf '\n== %s\n' "$*"; }
stop() { printf '\nSTOP: %s\n' "$*" >&2; exit 1; }
sha() { if command -v shasum >/dev/null; then shasum -a 256 "$1" | cut -d' ' -f1; else sha256sum "$1" | cut -d' ' -f1; fi; }

mkdir -p "$WORK"
cd "$WORK"   # never run Python from inside the data folder

say "1/5 Python"
arch_of() { "$1" -c 'import platform; print(platform.machine())' 2>/dev/null || echo "?"; }
py_ok() { "$1" -c 'import sys; v=sys.version_info; sys.exit(0 if (3,10)<=v[:2]<=(3,13) else 1)' 2>/dev/null; }
ARCH="$(arch_of "$PY")"
echo "$("$PY" --version 2>&1) at $(command -v "$PY" || echo "$PY"), architecture $ARCH"
APPLE_CHIP=0
if [ "$(uname -s)" = "Darwin" ] && [ "$(sysctl -n hw.optional.arm64 2>/dev/null || echo 0)" = "1" ]; then APPLE_CHIP=1; fi
if [ "$APPLE_CHIP" = "1" ] && [ "$ARCH" != "arm64" ]; then
  echo "This Mac has an Apple chip but this Python is an Intel build (it runs under Rosetta)."
  echo "Intel Python only gets TensorFlow 2.16, which may not run under Rosetta. Looking for an Apple-chip Python..."
  FOUND=""
  for c in /opt/homebrew/bin/python3.12 /opt/homebrew/bin/python3.13 /opt/homebrew/bin/python3.11 /opt/homebrew/bin/python3.10 \
           "$WORK/py-arm64/bin/python"; do
    if [ -x "$c" ] && py_ok "$c" && [ "$(arch_of "$c")" = "arm64" ]; then FOUND="$c"; break; fi
  done
  CONDA_BIN="${CONDA_EXE:-$(command -v conda || true)}"
  if [ -z "$FOUND" ] && [ -n "$CONDA_BIN" ]; then
    echo "none found; making one with conda in $WORK/py-arm64 (about 50 MB)"
    rm -rf "$WORK/py-arm64"
    CONDA_SUBDIR=osx-arm64 "$CONDA_BIN" create -y -q -p "$WORK/py-arm64" python=3.12 >/dev/null
    FOUND="$WORK/py-arm64/bin/python"
  fi
  if [ -n "$FOUND" ] && [ "$(arch_of "$FOUND")" = "arm64" ]; then
    PY="$FOUND"; ARCH=arm64; echo "using $PY ($("$PY" --version 2>&1), arm64)"
  else
    echo "WARNING: no Apple-chip Python found and no conda to make one; going on with the Intel build."
  fi
fi
py_ok "$PY" || stop "need Python 3.10 to 3.13. Set PYTHON=/path/to/python3.12"

say "2/5 Throwaway environment in $VENV (the model's .pkl files run code when they load)"
rm -rf "$VENV"
"$PY" -m venv "$VENV"
"$VENV/bin/pip" install -q --upgrade pip
if [ "$(uname -s)" = "Darwin" ] && [ "$ARCH" = "x86_64" ]; then
  "$VENV/bin/pip" install -q -r "$HERE/requirements.txt" "tensorflow==2.16.2" "keras==3.3.3"   # last Intel-Mac TensorFlow, with the Keras it shipped beside
else
  "$VENV/bin/pip" install -q -r "$HERE/requirements.txt" tensorflow
fi
TFV="$("$VENV/bin/python" -I -c 'import tensorflow as t; print(".".join(t.__version__.split(".")[:2]))' 2>/dev/null | tail -1)" \
  || stop "TensorFlow installed but will not import on this Python"
"$VENV/bin/pip" install -q "tf-keras==$TFV.*" || echo "note: no tf-keras for TensorFlow $TFV; the fallback reader is unavailable"
echo "TensorFlow $TFV"

say "3/5 Data (1.38 GB)"
find_root() {
  local d; d="$(find "$1" -maxdepth 4 -type d -name 1_Dataset -print -quit 2>/dev/null || true)"
  if [ -n "$d" ]; then dirname "$d"; fi
}
if [ -n "${COLDPLATE_DATA:-}" ]; then
  ROOT="$(find_root "$COLDPLATE_DATA")"; [ -n "$ROOT" ] || stop "no 1_Dataset/ under $COLDPLATE_DATA"
  printf '{"source": "local folder", "path": "%s", "pinned_sha256_checked": false}\n' "$ROOT" > "$PROV"
  echo "using $ROOT (not downloaded, checksum not checked)"
else
  DATA="$WORK/data"; ZIP="$WORK/ned-009_AIEmulator.zip"
  ROOT="$(find_root "$DATA")"
  if [ -n "$ROOT" ] && [ -f "$WORK/data.provenance.json" ]; then
    echo "already downloaded: $ROOT"; cp "$WORK/data.provenance.json" "$PROV"
  else
    rm -rf "$DATA"; mkdir -p "$DATA"
    echo "trying Dryad (the copy the split file pins)..."
    if curl -fL --retry 2 -C - -o "$ZIP" "$DRYAD_URL" && [ "$(head -c 2 "$ZIP")" = "PK" ]; then
      GOT="$(sha "$ZIP")"
      [ "$GOT" = "$PIN" ] || stop "Dryad zip SHA-256 is $GOT, the split file pins $PIN. Not using it."
      echo "checksum matches the pin"
      unzip -q "$ZIP" -d "$DATA"
      printf '{"source": "Dryad doi:10.5061/dryad.k0p2ngfp5 version 439456", "zip_sha256": "%s", "pinned_sha256_checked": true, "matches_pin": true}\n' "$GOT" > "$WORK/data.provenance.json"
    else
      rm -f "$ZIP"
      echo "Dryad did not serve the zip (it may want a sign-in). Using Hugging Face, which holds the same deposit unzipped."
      "$VENV/bin/python" -I - "$HF_DATASET" "$DATA" "$WORK/data.provenance.json" <<'PYEOF'
import json, sys
from huggingface_hub import HfApi, snapshot_download
repo, dest, prov = sys.argv[1:4]
rev = HfApi().dataset_info(repo).sha
snapshot_download(repo, repo_type="dataset", revision=rev, local_dir=dest)
json.dump({"source": f"Hugging Face dataset {repo}", "revision": rev, "pinned_sha256_checked": False,
           "note": "the split file pins the Dryad zip; the Hugging Face copy is unzipped, so that checksum cannot be checked"},
          open(prov, "w"))
print("Hugging Face revision", rev)
PYEOF
    fi
    ROOT="$(find_root "$DATA")"; [ -n "$ROOT" ] || stop "download finished but no 1_Dataset/ found under $DATA"
    cp "$WORK/data.provenance.json" "$PROV"
  fi
fi

say "4/5 Score (prints only overall R2 and RMSE; the touch is already logged on main)"
"$VENV/bin/python" -I "$HERE/nafems_score.py" --data "$ROOT" --provenance "$PROV" --out "$OUT"

say "5/5 For tracker row D248"
"$VENV/bin/python" -I - "$OUT" <<'PYEOF'
import json, sys
r = json.load(open(sys.argv[1])); s = r["scores"]; o = r["test_runs_outside"]["training_box"]; p = r.get("provenance", {})
print(f"RMSE {s['rmse_K']:.2f} K (published 1.94 K, gap {s['gap']['rmse_K']:+.2f} K)")
print(f"R2 pooled {s['r2_all_values']:.4f}, mean over nodes {s['r2_mean_over_nodes']:.4f} (published 0.998)")
print(f"Test runs outside the training-run box (runs 1-100): {o['runs']} of 400")
print("Training split: runs 1-100 trained; 1601-2000 are held-out solver data; 101-1600 unstated, excluded")
print(f"Data: {p.get('source','?')}" + (" (checksum matches pin)" if p.get("matches_pin") else " (pinned checksum not checked)"))
print(f"Keras: {r['versions']['keras_used']}")
print(f"Full record: {sys.argv[1]}")
PYEOF

if [ "${KEEP_VENV:-0}" != "1" ]; then rm -rf "$VENV"; echo "removed the throwaway environment"; fi

#!/usr/bin/env bash
# Download the surface files for a list of DrivAerML runs, at the pinned dataset revision.
#
#   studies/drivaerml/fetch.sh <ids-file> <out-dir>
#   JOBS=8 studies/drivaerml/fetch.sh <ids-file> <out-dir>     # 8 cars at a time
#
# <ids-file> holds one run ID per line (run_18 or 18). For each run it fetches the STL, the
# boundary VTP, the native cell areas and the three small reference files. Never the volume files.
# Large files are checked against the SHA-256 Hugging Face publishes for them (the LFS oid).
# Every file's SHA-256 goes to <out-dir>/fetch-manifest.tsv, in the order of <ids-file>. Re-running
# skips files that already match. Needs bash, curl and python3.
set -euo pipefail

REV="5d448b209bf654503c64ce7261c34fa125f46392"
REPO="neashton/drivaerml"
sha() { if command -v sha256sum >/dev/null; then sha256sum "$1" | cut -d' ' -f1; else shasum -a 256 "$1" | cut -d' ' -f1; fi; }

fetch_one() {  # fetch_one <run> <out-dir>: one car, its manifest lines go to <out>/<run>/.manifest.part
  local raw="$1" OUT="$2" n run listing f size oid dest got check
  n="${raw#run_}"; run="run_$n"
  mkdir -p "$OUT/$run"
  : > "$OUT/$run/.manifest.part"
  # Expected sizes and LFS digests for this run, from the dataset's file listing.
  listing="$(curl -fsS --retry 3 "https://huggingface.co/api/datasets/$REPO/tree/$REV/$run")"
  for f in "drivaer_$n.stl" "boundary_$n.vtp" "boundary_cell_area_$n.npy" \
           "force_mom_$n.csv" "force_mom_constref_$n.csv" "geo_ref_$n.csv"; do
    read -r size oid < <(python3 -I -c '
import json, sys
name = sys.argv[1]
for x in json.loads(sys.stdin.read()):
    if x["path"].rsplit("/", 1)[-1] == name:
        print(x.get("size", 0), (x.get("lfs") or {}).get("oid", "-")); break
else:
    sys.exit(f"{name} is not in the listing")' "$f" <<< "$listing")
    dest="$OUT/$run/$f"
    if [ -f "$dest" ] && [ "$(wc -c < "$dest" | tr -d ' ')" = "$size" ] && { [ "$oid" = "-" ] || [ "$(sha "$dest")" = "$oid" ]; }; then
      :  # already here and correct
    else
      curl -fsSL --retry 5 -C - "https://huggingface.co/datasets/$REPO/resolve/$REV/$run/$f" -o "$dest"
    fi
    got="$(sha "$dest")"
    if [ "$oid" != "-" ]; then
      [ "$got" = "$oid" ] || { echo "SHA-256 mismatch for $run/$f: got $got, expected $oid" >&2; return 1; }
      check="hf-lfs-oid"
    else
      [ "$(wc -c < "$dest" | tr -d ' ')" = "$size" ] || { echo "size mismatch for $run/$f" >&2; return 1; }
      check="size"
    fi
    printf '%s\t%s\t%s\t%s\t%s\n' "$run" "$f" "$size" "$got" "$check" >> "$OUT/$run/.manifest.part"
  done
  echo "fetched $run"
}

if [ "${1:-}" = "--one" ]; then fetch_one "$2" "$3"; exit; fi

IDS="${1:?usage: fetch.sh <ids-file> <out-dir>}"
OUT="${2:?usage: fetch.sh <ids-file> <out-dir>}"
mkdir -p "$OUT"
runs=$(sed 's/^run_//; /^[[:space:]]*$/d; s/^/run_/' "$IDS")
printf '%s\n' $runs | xargs -P "${JOBS:-1}" -I{} "$0" --one {} "$OUT"
MANIFEST="$OUT/fetch-manifest.tsv"
printf 'run\tfile\tbytes\tsha256\tverified_against\n' > "$MANIFEST"
for run in $runs; do cat "$OUT/$run/.manifest.part" >> "$MANIFEST"; rm -f "$OUT/$run/.manifest.part"; done
echo "manifest: $MANIFEST"

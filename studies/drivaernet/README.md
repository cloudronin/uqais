# Prepare DrivAerNet++ samples on a Mac

This branch prepares geometry only. No model, errors, or study results are involved. Run from the root of a fresh clone using Python 3.11–3.13, macOS curl and Git with push access to cloudronin/uqais. Run on AC power with an unmetered connection. A local APFS drive with 100 GB free is recommended. The full archive set is 442.91 GB. Each run prints the full size and free disk space and waits for OK before requesting files. Actual bytes depend on range support, buffering and retries. Manual downloads and --keep need extra space unless you remove completed files.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install numpy==2.3.5 trimesh==4.6.13
.venv/bin/python -m unittest discover -s studies/drivaernet
caffeinate -i .venv/bin/python studies/drivaernet/sample.py --push
```

[Harvard guestbook 601](https://dataverse.harvard.edu/api/guestbooks/601) requires a project purpose even for a signed-in user. The [Data Access API](https://guides.dataverse.org/en/latest/api/dataaccess.html#basic-file-access) defaults omitted identity fields to the account profile. The script asks only for missing fields and the purpose, and reuses the response in memory for the run. To override the account details for this submission, use --manual-profile. Without a token the normal download prompts for all five fields. No signed links or contact information go into the upload. Read [the license](NOTICE.md) before running.

Without --push the results stay local. With --push the script creates the public branch data/drivaernet-samples on origin only if it does not already exist. It uses the current HEAD as parent and adds only the samples, attribution and manifest using a temporary index. Use the supplied fresh clone so HEAD contains no private commits. No PR merge or main update. Rerun the same command after a network interruption. Local arrays are kept after upload. To use an external disk add `--cache /Volumes/YourDisk/DrivAerNet-v2-cache` every time. Use --plan to check selection without downloading.

## If Harvard rejects a signed link

Each archive is probed for a valid HTTP 206 Content-Range and a readable ZIP index. When supported, the reader seeks to matching members in 8 MiB windows. Otherwise it falls back to sequential ZIPs. A failed mid-archive range read stops for a retry. Automatic downloads use Harvard's guestbook API and resumable curl requests. Signed GETs failed in the cloud environment. If the Mac also fails, download the indicated file from [Harvard](https://doi.org/10.7910/DVN/OYU2FG) in your browser, disable automatic ZIP opening, place it unchanged under ~/DrivAerNet-v2-cache and rerun. Only the current file is needed for independent ZIPs. For byte-split fastbacks, keep all eight parts together. True multi-disk ZIPs with separate disk numbers are unsupported.

Only verified automatically downloaded .part files are deleted after an archive checkpoint. Browser-supplied files are left alone. If disk space is limited, remove each manually supplied ZIP after progress.json records its completion. If a transfer cannot resume, move that incomplete .part aside and retry. Do not reuse the cache for different sampling protocols. A damaged saved array stops the run.

## Selection and format

The three split source hashes and sizes in sources.json are from the author's Hugging Face release. After removing DrivAer_ the sets matched [the public splits at f473206](https://github.com/Mohamedelrefaie/DrivAerNet/tree/f473206/train_val_test_splits). The amended study assumes the model trained and validated only on the F_D subsets. PaddleScience's missing data.tar prevents independent confirmation. The validation gate is still required.

selection.json freezes 300 training and 150 validation fastbacks by the same salted order. All pools require an ID in both updated truth and frontal-area files. See prereg.md for the amendment. To reproduce the list, run python build_selection.py INPUT_DIRECTORY from this folder with train.txt, val.txt, test.txt, drag.csv and areas.csv matching sources.json. For F_D use the official test pool. For F_S, E_S and N_S use the union of train and validation excluding official test IDs. Within each type sort by SHA-256 of UTF-8 `uqais-nwc27-drivaernet-v1:` followed immediately by the prefix-stripped ID with its original zero padding. Take 220 method then 150 audit cars. The selected F_D test cars are no longer untouched for CarBench. Other types' official test IDs stay reserved.

Each STL is read individually. The seed is the first eight bytes (big endian) of SHA-256 of `uqais-stl-5000-v1:` plus the ID. NumPy default_rng selects up to 100,000 vertices without replacement, then 5,000 from that cloud with the same generator. A local .cloud.npy file retains the larger sample. Only 5,000 points per car are published with --push. The length, width and height are full mesh spans along X, Y and Z. A per-car JSON checkpoint records member path, size, SHA-256 and array hashes. Reruns verify completed cars before skipping them. No raw STL persists. The signed download archives have no usable Harvard checksum where marked unavailable. Size, SHA-256, ZIP member CRC and array hashes are recorded or checked. The upload has 8 float32 NPY shards of up to 250 cars, in manifest.shards order. Use `np.load(path, allow_pickle=False)[i]` for the corresponding shard ID at index i. See NOTICE.md for attribution.

## Test Harvard access before transferring archives

Set DATAVERSE_TOKEN or DATAVERSE_API_TOKEN locally. The chat secret is available only to the cloud instance. For macOS zsh, from the repository root run these lines individually.

```zsh
read -s "DATAVERSE_TOKEN?Harvard Dataverse token: "
export DATAVERSE_TOKEN
.venv/bin/python studies/drivaernet/sample.py --check-access
```

Type OK, then enter your project purpose and any missing fields. The test checks the account, requests a guestbook grant and tries to open the first detailed fastback ZIP index. It never falls back to downloading a complete archive or pushes data. An API login alone does not verify file access. In cloud testing login and guestbook succeeded but the signed ZIP GET returned HTTP 404. If this happens on your Mac, avoid starting the automatic transfer until resolved. The existing manual ZIP option remains available.

The token is sent to the Harvard API through curl configuration on stdin. Signed downloads use the returned short-lived link without forwarding the API token to storage providers.

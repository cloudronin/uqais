# Prepare DrivAerNet++ samples on a Mac

This branch prepares geometry only. No model, errors, or study results are involved. Run from the root of a fresh clone using Python 3.11–3.13, macOS curl and Git with push access to cloudronin/uqais. Run on AC power with an unmetered connection. A local APFS drive with 100 GB free is recommended. Allow 443 GB of network transfer. Manual downloads and --keep need extra space unless you remove completed files.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install numpy==2.3.5 trimesh==4.6.13
.venv/bin/python -m unittest discover -s studies/drivaernet
caffeinate -i .venv/bin/python studies/drivaernet/sample.py --push
```

The script asks once per invocation for name and email to send to Harvard for each download grant. It uses George Washington University (D.Eng. alumnus), Independent Researcher, AI Credibility and Assurance, and the NWC27 research purpose. Edit guest() for another researcher. No signed links or contact information go into the upload. Read [the license](NOTICE.md) before running.

Without --push the results stay local. With --push the script creates the public branch data/drivaernet-samples on origin only if it does not already exist. It uses the current HEAD as parent and adds only the samples, attribution and manifest using a temporary index. Use the supplied fresh clone so HEAD contains no private commits. No PR merge or main update. Rerun the same command after a network interruption. Local arrays are kept after upload. To use an external disk add `--cache /Volumes/YourDisk/DrivAerNet-cache` every time. Use --plan to check selection without downloading.

## If Harvard rejects a signed link

Automatic downloads use Harvard's guestbook API and resumable curl requests. Signed GETs failed in the cloud environment. If the Mac also fails, download the indicated file from [Harvard](https://doi.org/10.7910/DVN/OYU2FG) in your browser, disable automatic ZIP opening, place it unchanged under ~/DrivAerNet-cache and rerun. Only the current file is needed for independent ZIPs. For byte-split fastbacks, keep all eight parts together. True multi-disk ZIPs with separate disk numbers are unsupported.

Only verified automatically downloaded .part files are deleted after an archive checkpoint. Browser-supplied files are left alone. If disk space is limited, remove each manually supplied ZIP after progress.json records its completion. If a transfer cannot resume, move that incomplete .part aside and retry. Do not reuse the cache for different sampling protocols. A damaged saved array stops the run.

## Selection and format

The three split source hashes and sizes in sources.json are from the author's Hugging Face release. After removing DrivAer_ the sets matched [the public splits at f473206](https://github.com/Mohamedelrefaie/DrivAerNet/tree/f473206/train_val_test_splits). The amended study assumes the model trained and validated only on the F_D subsets. PaddleScience's missing data.tar prevents independent confirmation. The validation gate is still required.

selection.json freezes 2,776 training and 595 validation fastbacks. For F_D use the official test pool. For F_S, E_S and N_S use the union of train and validation excluding official test IDs. Within each type sort by SHA-256 of UTF-8 `uqais-nwc27-drivaernet-v1:` followed immediately by the prefix-stripped ID with its original zero padding. Take 220 method then 150 audit cars. The selected F_D test cars are no longer untouched for CarBench. Other types' official test IDs stay reserved.

Each STL is read individually. The seed is the first eight bytes (big endian) of SHA-256 of `uqais-stl-5000-v1:` plus the ID. NumPy default_rng selects vertices without replacement. Raw sampled spans are recorded in XYZ order. The signed download archives have no usable Harvard checksum where marked unavailable. Size, SHA-256, ZIP member CRC and array hashes are recorded or checked. The upload has 20 float32 NPY shards of up to 250 cars, in manifest.shards order. Use `np.load(path, allow_pickle=False)[i]` for the corresponding shard ID at index i. See NOTICE.md for attribution.

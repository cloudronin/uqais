# Prepare DrivAerNet++ samples on a Mac

Harvard stores all 15 mesh ZIPs on a managed Globus collection. The regular signed HTTP route returned 404 even for a valid token and an unexpired URL. The request with `format=GlobusTransfer` returned HTTP 303 to Harvard's transfer app, and the app's transfer parameters identified the correct first fastback ZIP. Dataverse 6.12.1 [implements this redirect](https://github.com/IQSS/dataverse/blob/v6.12.1/src/main/java/edu/harvard/iq/dataverse/api/DownloadInstanceWriter.java#L226). Its [Globus storage driver](https://github.com/IQSS/dataverse/blob/v6.12.1/src/main/java/edu/harvard/iq/dataverse/dataaccess/GlobusOverlayAccessIO.java#L241-L248) can return no HTTP stream. HTTP range selection is unavailable for this collection.

This script prepares geometry only. The automatic mode uses the local Globus collection after one-time setup. The browser workflow remains available as a fallback. A Harvard API token alone cannot transfer files.

## Setup and access test

Run from the root of a clean clone of study/drivaernet-prep using Python 3.11–3.13, macOS curl and Git. On an existing checkout, update with `git pull --ff-only`. For a fresh checkout create the environment once.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install numpy==2.3.5 trimesh==4.6.13
.venv/bin/python -m unittest discover -s studies/drivaernet
.venv/bin/python studies/drivaernet/sample.py --plan
```

Set DATAVERSE_TOKEN or DATAVERSE_API_TOKEN locally. A chat secret is available only in the cloud. Run these zsh lines individually.

```zsh
read -s "DATAVERSE_TOKEN?Harvard Dataverse token: "
export DATAVERSE_TOKEN
.venv/bin/python studies/drivaernet/sample.py --check-access
```

After OK, give the research purpose for [guestbook 601](https://dataverse.harvard.edu/api/guestbooks/601). The [Data Access API](https://guides.dataverse.org/en/latest/api/dataaccess.html#basic-file-access) uses your account for omitted identity fields. Only missing fields are requested unless you pass --manual-profile. The script uses the key only for Harvard API calls and keeps it out of command arguments. It does not put contact information or signed links in the upload.

The test checks all file records against sources.json, obtains the Globus redirect for F_D_WM_WW_1.zip and checks the source mapping. It does not start a transfer, download the archive, or push to Git. The check retries transient missing-list responses from the same Harvard callback. If the list remains unavailable, use the dataset page to request a fresh handoff.

## Automatic sequential transfers on macOS

Use this mode for one unattended run. The script discovers the [Globus Connect Personal](https://www.globus.org/globus-connect-personal) collection on the computer running the command. It uses the [Globus CLI](https://docs.globus.org/cli/) login for transfers and the separate Harvard API token for the guestbook, temporary read permission and [transfer monitoring](https://guides.dataverse.org/en/latest/developers/globus-api.html). No Globus credentials need to be sent to chat.

1. Install Globus Connect Personal, register a personal collection and keep it running. Give it read and write access to `~/DrivAerNet-v2-cache`. Use the same Globus identity for the CLI. To use an external drive, grant access to its folder and append the same `--cache /Volumes/YourDisk/DrivAerNet-v2-cache` to every sampler invocation.
2. Install the CLI into the existing virtual environment, log in once and test both sides. Set the Harvard token in this shell as shown above.

```sh
mkdir -p ~/DrivAerNet-v2-cache
.venv/bin/python -m pip install globus-cli==3.45.0
.venv/bin/globus login
.venv/bin/python studies/drivaernet/sample.py --auto-globus --check-access
```

The preflight uses a temporary marker to check that the local collection sees the correct cache path. It verifies Harvard's first source mapping and builds a dry-run transfer. It does not grant read permissions, test destination writes through Globus, download ZIPs or publish anything. Follow any Globus consent instructions in Terminal and retry if prompted.

3. Start the run on AC power with the lid open and an unmetered connection.

```sh
caffeinate -i .venv/bin/python studies/drivaernet/sample.py --auto-globus
```

Confirm the plan and enter the project purpose once for this run. No per-file interaction is required during normal operation. The 15 ZIPs total 442.91 GB. Allow 100 GB free for sequential processing, including the possibility of eight fastback parts forming a single ZIP. Keep the default cleanup on unless you have space for all the archives.

The script requests access for one file, submits one checksum-verified transfer, registers the task ID with Harvard and polls Globus. It checks the completed file size, records SHA-256, samples the selected members, saves a checkpoint and removes only its own verified incoming copies. Split parts are kept until the whole group is processed. Use --keep to retain automatic copies. Manually placed ZIPs are never deleted. Without --push the results stay local.

### If the Mac's collection cannot be found

The CLI login identifies you. The separate Globus Connect Personal app registers this Mac as a destination. Open the app, finish setup with the same account as `.venv/bin/globus whoami`, and leave it running. In the menu bar app, open **Preferences > Access** and allow read and write access to the cache folder.

If `.venv/bin/globus endpoint local-id` fails, the sampler prints the diagnostic and checks your account's personal collections. You can also list them with `.venv/bin/globus endpoint search --filter-scope my-gcp-endpoints`. If several appear, append `--collection-id UUID` to both commands above, replacing `UUID` with this Mac's collection ID. Even with an explicit ID, the sampler stops if Globus cannot see the temporary file in the cache. Rerun the preflight before starting the transfers.

### Restarting

Run the same command with the same cache and Globus account. Stopping Python does not cancel an active Globus transfer. Keep the `uqais-incoming` directory and JSON state in place. The saved submission ID guards against submitting a transfer twice if the reply was lost. A known task is monitored again without resubmitting it. If a task fails, processing stops. Inspect it with `.venv/bin/globus task show TASK_ID`, address the reported problem, then rerun. Failed partial files and their .failed.json records are retained for inspection. A new attempt uses a fresh destination.

The Harvard source check has been verified live. The 15-file loop, interruption recovery and cleanup have been tested with simulated transfers. Real permissions, destination writes and throughput require the signed-in Mac.

## Browser fallback

1. Install [Globus Connect Personal](https://www.globus.org/globus-connect-personal) and set up a collection on the Mac. Keep it running and allow write access to the destination folder. Have about 100 GB free if moving completed archives off disk. The full set is 442.91 GB. Use external storage if needed, adding `--cache /Volumes/YourDisk/DrivAerNet-v2-cache` on every run.
2. Start the script below. For each missing archive it opens Harvard's Globus page in your browser. Sign in, choose your collection and transfer the indicated file to the printed folder (by default ~/DrivAerNet-v2-cache). Use the exact filename shown. Wait for Globus to report success before pressing Enter. The script checks size, hashes the ZIP, samples selected members and checkpoints progress. This browser mode leaves manually transferred files in place.
3. Once the script prints “Checkpoint saved”, you can move the named ZIPs off disk. Keep the first eight files together if they form one byte-split ZIP. True multi-disk ZIPs with separate disk numbers are unsupported. If space runs low, quit and rerun after moving completed ZIPs. Never remove the progress file or cached samples during a run.

```sh
caffeinate -i .venv/bin/python studies/drivaernet/sample.py --open-globus
```

If the browser transfer fails, use [Harvard's dataset page](https://doi.org/10.7910/DVN/OYU2FG) and its Globus option. You can also run without --open-globus to process existing ZIPs offline. The script pauses at a missing ZIP and reports the required path. Rerunning reuses completed archives and verifies per-car checkpoints.

## Publish only after verification

Read [the data license](NOTICE.md). Without --push the outputs stay local. Once all checkpoints are complete, run the following from the same clean checkout, including the same --cache option if applicable.

```sh
.venv/bin/python studies/drivaernet/sample.py --push
```

This creates the public branch data/drivaernet-samples on origin only if it does not already exist. It uses the current HEAD as parent and adds only the small sampled clouds, attribution and manifest using a temporary Git index. Use a clean clone so HEAD contains no private commits. No PR merge or main update.

## Selection and format

The three split source hashes and sizes in sources.json are from the author's Hugging Face release. After removing DrivAer_ the sets matched [the public splits at f473206](https://github.com/Mohamedelrefaie/DrivAerNet/tree/f473206/train_val_test_splits). The amended study assumes the model trained and validated only on the F_D subsets. PaddleScience's missing data.tar prevents independent confirmation. The validation gate is still required.

selection.json freezes 300 training and 150 validation fastbacks by the same salted order. All pools require an ID in both updated truth and frontal-area files. See prereg.md for the amendment. To reproduce the list, run python build_selection.py INPUT_DIRECTORY from this folder with train.txt, val.txt, test.txt, drag.csv and areas.csv matching sources.json. For F_D use the official test pool. For F_S, E_S and N_S use the union of train and validation excluding official test IDs. Within each type sort by SHA-256 of UTF-8 `uqais-nwc27-drivaernet-v1:` followed immediately by the prefix-stripped ID with its original zero padding. Take 220 method then 150 audit cars. The selected F_D test cars are no longer untouched for CarBench. Other types' official test IDs stay reserved.

Each STL is read individually. The seed is the first eight bytes (big endian) of SHA-256 of `uqais-stl-5000-v1:` plus the ID. NumPy default_rng selects up to 100,000 vertices without replacement, then 5,000 from that cloud with the same generator. A local .cloud.npy file retains the larger sample. Only 5,000 points per car are published with --push. The length, width and height are full mesh spans along X, Y and Z. A per-car JSON checkpoint records member path, size, SHA-256 and array hashes. Reruns verify completed cars before skipping them. No raw STL persists. The signed download archives have no usable Harvard checksum where marked unavailable. Size, SHA-256, ZIP member CRC and array hashes are recorded or checked. The upload has 8 float32 NPY shards of up to 250 cars, in manifest.shards order. Use `np.load(path, allow_pickle=False)[i]` for the corresponding shard ID at index i. See NOTICE.md for attribution.

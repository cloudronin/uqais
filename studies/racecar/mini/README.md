<!-- SPDX-License-Identifier: CC-BY-NC-4.0 -->
<!-- SPDX-FileCopyrightText: 2026 Vishnu Vettrivel -->
# From a macOS update to the running batch, on the Mac mini

One command, typed once after the update, the FileVault password, `settings-28-days.sh` and opening Dropbox:

```bash
bash /Users/vishnu/racecar/mini-28-days/after-update.sh
```

**Running it is the go for the batch.** It stops at the first thing that is wrong, prints one line that begins with `STOPPED at step`,
and does nothing after it. When all is well it prints a line that begins with `BATCH RUNNING`. Everything is also in `after-update-log.txt`.

These files are the record of what runs there. They are used from `<root>/mini-28-days/`, outside the checkout, because the script brings
the checkout itself to the commit it names (`COMMIT` in `after_update.py`).

| Steps | What |
|---|---|
| 1 to 8, about a minute, someone at the Mac | no solver or batch running; pilot car c179 misses no check at 0.25 m that it passed at 0.32 m; macOS updated; Mac settings; Dropbox; OpenFOAM starts; disk; the code can be brought to `COMMIT` |
| 9, about 2.2 hours, detached from the window | the base car again, judged by [CHECK-RULE.md](CHECK-RULE.md) |
| 10 to 14 | the code to `COMMIT`; the race car tests; the 0.32 m pilot results moved (not deleted) to `dataset/pilot-h032`; `batch-config.json` (0.25 m mesh, 2500 iterations, averaged fields, heartbeat command); the batch, in a session of its own |
| after the start, detached | the batch's first case is watched. If the pause it causes names only the final pressure residual, the pause is cleared and the batch goes on (Vishnu, 2026-12-26). Any other miss leaves the batch paused. The 0.01 check and the case's record stay as they are; the pause text is kept in `cleared-pause.txt` and noted in `batch.log` |

| File | What it is |
|---|---|
| `after-update.sh`, `after_update.py` | the command and its work |
| `after_update_check.py`, `CHECK-RULE.md` | the base car check and its rule, written before any rerun |
| `settings-28-days.sh` | the Mac's settings for a long run; shows them, asks, can undo |
| `send-heartbeat.sh` | copies the batch's sign of life into the Dropbox folder |
| `send-learning-curve.sh` | **not installed on the mini yet (2026-12-26), and not tried there.** Puts the learning curve's files (`cfd/learning_curve.py`, D-111) beside the heartbeat in the Dropbox folder. Its header says which one line `send-heartbeat.sh` needs to call it |
| `after_update_test.py` | 19 cases on a stand-in folder with a stand-in solver: one good start, 13 stops, 5 ways the first case can end |

# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# SPDX-FileCopyrightText: 2026 Vishnu Vettrivel
"""The batch's sign of life (Vishnu, 2026-12-25), so that someone elsewhere can see that it has stopped.

While the batch runs, a thread writes <root>/heartbeat.json every EVERY_S seconds and once more when the
batch ends. After each write it runs the command given with --heartbeat-cmd, if any, which carries the file
off the machine; the command finds the file's path in $HEARTBEAT. Nothing here can stop or delay a case: a
command that fails or hangs is given up and noted in the file's next version.

How to read it from elsewhere:
- "written" older than 30 minutes (three missed writes): the machine is off, waiting for a login, offline,
  or the batch was killed. That is the alarm; no message can be sent by a machine that is off.
- "state" is not "running": the batch ended by itself; "last_error" says why, if something went wrong.
- "running", but "iteration" and "stage" did not change in an hour: the solver is stuck.

The file holds no path, no user name and no machine name.
"""

import json
import os
import re
import subprocess
import threading
import time

EVERY_S = 600        # six writes for every hourly look, so one lost write is not an alarm
CMD_TIMEOUT_S = 60


def progress(case):
    """(stage, iteration) of a case that is running, from its own files; None where there is none yet."""
    stage = iteration = None
    try:
        stage = (case / "stages.txt").read_text().split()[-1]
        logs = [p for s in ("simpleFoam", "foamRun") for p in case.glob(f"log.{s}*")]
        with open(max(logs, key=lambda p: p.stat().st_mtime), "rb") as f:
            f.seek(max(0, os.fstat(f.fileno()).st_size - 65536))
            iteration = int(re.findall(rb"^Time = (\d+)", f.read(), flags=re.M)[-1])
    except (OSError, ValueError, IndexError):
        pass
    return stage, iteration


class Heartbeat(threading.Thread):
    def __init__(self, root, runs_root, counts, planned, cmd=None):
        """counts: a function that returns (cases finished, cases failed)."""
        super().__init__(daemon=True)
        self.path, self.root, self.runs_root = root / "heartbeat.json", root, runs_root
        self.counts, self.planned, self.cmd = counts, planned, cmd
        self.state, self.case, self.error, self.cmd_error = "running", None, None, None
        self.over = threading.Event()

    def note(self, text):
        """The last thing that went wrong, on one line and without the machine's own paths."""
        text = " ".join(str(text).replace(str(self.root), "<root>").split())
        self.error = re.sub(r"/(?:Users|home|private|var|Volumes)/\S*", "<path>", text)[:300]

    def write(self):
        stage, iteration = progress(self.runs_root / self.case) if self.case and self.state == "running" else (None, None)
        finished, failed = self.counts()
        d = {"written": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "every_s": EVERY_S, "state": self.state,
             "case": self.case, "stage": stage, "iteration": iteration, "cases_finished": finished,
             "cases_failed": failed, "cases_planned": self.planned, "last_error": self.error,
             "last_send_error": self.cmd_error}
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(d, indent=1) + "\n")
        os.replace(tmp, self.path)

    def beat(self):
        try:
            self.write()
            if self.cmd:
                r = subprocess.run(self.cmd, shell=True, env={**os.environ, "HEARTBEAT": str(self.path)}, timeout=CMD_TIMEOUT_S,
                                   stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                self.cmd_error = f"exit code {r.returncode}" if r.returncode else None
        except subprocess.TimeoutExpired:
            self.cmd_error = f"no answer in {CMD_TIMEOUT_S} s"
        except Exception as e:  # noqa: BLE001 - a sign of life must never stop the batch
            self.cmd_error = type(e).__name__

    def run(self):
        self.beat()
        while not self.over.wait(EVERY_S):
            self.beat()

    def end(self, state):
        """The last word: written and sent before the batch exits."""
        self.over.set()
        self.join(CMD_TIMEOUT_S + 5)
        self.state = state
        self.beat()

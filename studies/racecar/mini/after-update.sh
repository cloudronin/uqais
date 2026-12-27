#!/bin/sh
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# SPDX-FileCopyrightText: 2026 Vishnu Vettrivel
# The one command for after the macOS update. Running it is the go to start the full batch, if every check passes.
#   bash /Users/vishnu/racecar/mini-28-days/after-update.sh
# The work is in after_update.py, beside this file.
here="$(cd "$(dirname "$0")" && pwd)"
exec "$here/../.venv/bin/python" "$here/after_update.py" "$@"

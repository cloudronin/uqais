#!/bin/sh
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# SPDX-FileCopyrightText: 2026 Vishnu Vettrivel
# Copies the batch's heartbeat into Dropbox. The batch runs it after every write (--heartbeat-cmd, or
# "heartbeat_cmd" in batch-config.json) and passes the file's path in $HEARTBEAT. It holds no path or name.
# The file is swapped in whole, so Dropbox never uploads half of one.
to="${HEARTBEAT_TO:-/Users/vishnu/Dropbox/uqais-heartbeat}"
[ -d "$(dirname "$to")" ] || exit 4                 # no Dropbox folder
mkdir -p "$to" && cp "$HEARTBEAT" "$HEARTBEAT.sending" && mv "$HEARTBEAT.sending" "$to/heartbeat.json" || exit 5
pgrep -xq Dropbox || exit 3                         # copied, but Dropbox is not running, so it stays on this Mac

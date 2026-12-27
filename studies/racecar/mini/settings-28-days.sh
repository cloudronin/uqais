#!/bin/bash
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# SPDX-FileCopyrightText: 2026 Vishnu Vettrivel
# Set this Mac mini up to run for 28 days without stopping. You run it; it asks before it changes anything.
#   bash settings-28-days.sh          show the values, say what would change, ask, then change them
#   bash settings-28-days.sh --check  show the values only; changes nothing, needs no password
#   bash settings-28-days.sh --undo   put back the values from before the first run
# Run it AFTER the macOS update: an update can reset these settings.
set -u
here="$(cd "$(dirname "$0")" && pwd)"; saved="$here/settings-before.txt"
su=/Library/Preferences/com.apple.SoftwareUpdate; st=/Library/Preferences/com.apple.commerce

# kind | key | wanted | what it does
items="pmset|sleep|0|never sleep
pmset|disksleep|0|never put disks to sleep
pmset|powernap|0|no background work during sleep
pmset|autorestart|1|start up again after a power cut
$su|AutomaticDownload|0|do not download macOS updates by itself
$su|AutomaticallyInstallMacOSUpdates|0|do not install macOS updates by itself
$su|CriticalUpdateInstall|0|do not install security responses and system files by itself (these can restart the Mac)
$st|AutoUpdate|0|do not update App Store apps by itself"

get() { # kind key -> value, or "not set"
  local v
  if [ "$1" = pmset ]; then v="$(pmset -g custom | awk -v k="$2" '/^AC Power/{ac=1;next} /^[A-Z].*Power:/{ac=0} ac && $1==k {print $2; exit}')"
  else v="$(defaults read "$1" "$2" 2>/dev/null)"; fi
  echo "${v:-not set}"
}
put() { # kind key value
  if [ "$1" = pmset ]; then [ "$3" = "not set" ] || sudo pmset -a "$2" "$3"
  elif [ "$3" = "not set" ]; then sudo defaults delete "$1" "$2" 2>/dev/null
  elif [ "$3" = 1 ]; then sudo defaults write "$1" "$2" -bool true
  else sudo defaults write "$1" "$2" -bool false; fi
}
show() { # prints the table; sets changes=number of values that differ from the wanted ones
  changes=0; printf '%-34s %-9s %-9s %s\n' "Setting" "Now" "Wanted" "What it does"
  while IFS='|' read -r kind key want what; do
    now="$(get "$kind" "$key")"; mark=""; [ "$now" = "$want" ] || { mark="  <- would change"; changes=$((changes+1)); }
    printf '%-34s %-9s %-9s %s%s\n' "$key" "$now" "$want" "$what" "$mark"
  done <<< "$items"
}

echo "$(sw_vers -productName) $(sw_vers -productVersion)   $(date '+%Y-%m-%d %H:%M')"; echo
if [ "${1:-}" = --undo ]; then
  [ -f "$saved" ] || { echo "Nothing to undo: $saved does not exist."; exit 1; }
  echo "This puts back:"; while IFS='|' read -r kind key val; do echo "  $key: $(get "$kind" "$key") -> $val"; done < "$saved"
  read -r -p "Type yes to go on: " a < /dev/tty; [ "$a" = yes ] || { echo "Nothing changed."; exit 0; }
  sudo -v || exit 1
  while IFS='|' read -r kind key val <&3; do put "$kind" "$key" "$val"; done 3< "$saved"
  bad=0; while IFS='|' read -r kind key val; do n="$(get "$kind" "$key")"; [ "$n" = "$val" ] || { echo "NOT put back: $key is $n, was $val"; bad=1; }; done < "$saved"
  [ $bad = 0 ] && { mv "$saved" "$saved.undone"; echo "Done. All values are back."; }; exit $bad
fi

show; echo
echo "Not changed by this script:"
echo "  $(fdesetup status | head -1) After any restart, a power cut included, the Mac waits for your password, and nothing runs until you type it."
echo "  Malware definitions (ConfigDataInstall: $(get "$su" ConfigDataInstall)) keep updating; they need no restart."
echo
[ "${1:-}" = --check ] && { echo "Check only: nothing changed."; exit 0; }
[ "$changes" = 0 ] && { echo "Everything is already as wanted. Nothing to change."; exit 0; }
echo "$changes setting(s) will change. What you give up: until you undo this, the Mac does not install security fixes by itself."
echo "Your password is needed. To undo later: bash \"$here/settings-28-days.sh\" --undo"
read -r -p "Type yes to go on: " a < /dev/tty; [ "$a" = yes ] || { echo "Nothing changed."; exit 0; }
sudo -v || exit 1
if [ ! -f "$saved" ]; then while IFS='|' read -r kind key want what; do echo "$kind|$key|$(get "$kind" "$key")"; done <<< "$items" > "$saved"; fi
while IFS='|' read -r kind key want what <&3; do [ "$(get "$kind" "$key")" = "$want" ] || put "$kind" "$key" "$want"; done 3<<< "$items"
echo; echo "After:"; show; echo
if [ "$changes" = 0 ]; then echo "Done. All values are as wanted."; else echo "$changes value(s) did NOT change; set those by hand in System Settings."; fi
echo "Please also look at System Settings > General > Software Update > (i): the automatic switches should be off, except malware definitions."
[ "$changes" = 0 ]

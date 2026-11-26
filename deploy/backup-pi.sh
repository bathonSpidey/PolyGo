#!/usr/bin/env bash
# Copies the files that exist only on the PolyGo Pi to this PC, into a new dated folder, and checks the copies.
# Run in Git Bash:   bash deploy/backup-pi.sh [user@host] [backup folder]
# Away from home:    bash deploy/backup-pi.sh spidey@<the Pi's Tailscale address>
# The backup holds private data, so it goes OUTSIDE the code folder. The Claude token is not included (make a new one).
set -euo pipefail

HOST="${1:-spidey@polygo.local}"
DEST_ROOT="${2:-/e/PolyGo-backup}"
KEY="${POLYGO_SSH_KEY:-$HOME/.ssh/polygo_zero}"
FILES="devices.json glossary.txt corrections.jsonl stats.json keepalive.json"
SSH=(ssh -i "$KEY" -o ConnectTimeout=15 "$HOST")

DEST="$DEST_ROOT/$(date +%Y-%m-%d_%H%M%S)"

# Which of them exist (a new server has no corrections yet). The phone list must be there.
PRESENT=$("${SSH[@]}" "cd polygo && for f in $FILES; do [ -f \$f ] && echo \$f; done; true" | tr '\n' ' ')
case " $PRESENT " in *" devices.json "*) ;; *) echo "devices.json not found on the Pi: nothing backed up" >&2; exit 1 ;; esac

mkdir -p "$DEST"
"${SSH[@]}" "cd polygo && tar -cf - $PRESENT" | tar -xf - -C "$DEST"

# Every copy must be identical to the file on the Pi.
REMOTE_SUMS=$("${SSH[@]}" "cd polygo && sha256sum $PRESENT" | awk '{print $1, $2}')
LOCAL_SUMS=$(cd "$DEST" && sha256sum $PRESENT | awk '{sub(/^\*/, "", $2); print $1, $2}')
if [ "$REMOTE_SUMS" != "$LOCAL_SUMS" ]; then
  echo "the copies differ from the Pi (a file may have changed while copying): run it again" >&2
  exit 1
fi

echo "Backed up and verified: $PRESENT"
echo "Saved in: $DEST"

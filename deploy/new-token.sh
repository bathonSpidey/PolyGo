#!/usr/bin/env bash
# Run ON the Pi to give PolyGo a new Claude token:   bash ~/polygo/new-token.sh
# First make the token:   ~/.npm-global/bin/claude setup-token
set -euo pipefail

read -rsp "Paste the new token (nothing shows while you paste), then press Enter: " T
echo
T="${T//[[:space:]]/}"
if [[ "$T" != sk-ant-oat* ]]; then
  echo "That does not look like a Claude token. Nothing was changed." >&2
  exit 1
fi

D="$HOME/.config/systemd/user/polygo-api.service.d"
mkdir -p "$D"
if [ -f "$D/token.conf" ]; then cp -p "$D/token.conf" "$D/token.conf.old"; fi   # the previous one, kept for undo
(umask 077; printf '[Service]\nEnvironment=CLAUDE_CODE_OAUTH_TOKEN=%s\n' "$T" > "$D/token.conf")
chmod 600 "$D/token.conf"
echo "Stored (${#T} characters)."

systemctl --user daemon-reload
systemctl --user restart polygo-api
sleep 4
echo "PolyGo is: $(systemctl --user is-active polygo-api)"
echo "Now translate one sentence in PolyGo to check the new token."
echo "To go back to the previous token:  mv $D/token.conf.old $D/token.conf && systemctl --user daemon-reload && systemctl --user restart polygo-api"

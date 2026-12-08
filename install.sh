#!/usr/bin/env bash
# Installe l'anti-veille pour Claude Code (Linux avec systemd).
#   ./install.sh                         installe dans ~/.local/bin
#   BIN_DIR=/autre/dossier ./install.sh  installe ailleurs
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BIN_DIR="${BIN_DIR:-$HOME/.local/bin}"
SETTINGS="$HOME/.claude/settings.json"

err() { echo "erreur : $*" >&2; exit 1; }

[ "$(uname -s)" = Linux ] || err "uniquement pour Linux avec systemd (pas macOS, pas Windows/WSL)."
for c in systemd-inhibit systemd-run systemctl python3 logger; do
    command -v "$c" >/dev/null || err "commande manquante : $c"
done
systemctl --user show-environment >/dev/null 2>&1 \
    || err "l'instance systemd utilisateur ne répond pas (systemctl --user)."

mkdir -p "$BIN_DIR"
install -m 755 "$REPO/bin/attendre-agents" "$REPO/bin/hook-inhibit-agents" "$BIN_DIR/"
echo "scripts installés dans $BIN_DIR"

CMD="$BIN_DIR/hook-inhibit-agents"
case "$CMD" in *" "*) CMD="\"$CMD\"" ;; esac
python3 -I "$REPO/lib/reglages_hook.py" add "$SETTINGS" "$CMD"

# Un verrou déjà posé tourne avec l'ancienne version : on le relance.
if systemctl --user is-active --quiet inhibit-agents; then
    systemctl --user stop inhibit-agents
    "$BIN_DIR/hook-inhibit-agents" </dev/null
    echo "verrou en cours relancé avec la nouvelle version"
fi

cat <<EOF

Installé. Les nouvelles sessions Claude Code utilisent le hook.
Dans une session déjà ouverte : tape /hooks une fois, ou redémarre-la.

Vérifier après avoir envoyé un message à Claude :
  systemd-inhibit --list | grep claude-agents
EOF

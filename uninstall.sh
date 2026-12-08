#!/usr/bin/env bash
# Désinstalle l'anti-veille : retire le hook, arrête le verrou, supprime les scripts.
#   ./uninstall.sh                         (si installé dans ~/.local/bin)
#   BIN_DIR=/autre/dossier ./uninstall.sh
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BIN_DIR="${BIN_DIR:-$HOME/.local/bin}"
SETTINGS="$HOME/.claude/settings.json"

python3 -I "$REPO/lib/reglages_hook.py" remove "$SETTINGS"
systemctl --user stop inhibit-agents 2>/dev/null && echo "verrou arrêté" || true
rm -f "$BIN_DIR/attendre-agents" "$BIN_DIR/hook-inhibit-agents"
echo "scripts supprimés de $BIN_DIR"

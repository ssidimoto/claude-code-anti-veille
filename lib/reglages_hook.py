#!/usr/bin/env python3
"""Ajoute ou retire le hook anti-veille dans le settings.json de Claude Code.

    reglages_hook.py add    <settings.json> <commande du hook>
    reglages_hook.py remove <settings.json>

Ne touche qu'à sa propre entrée (repérée par le nom « hook-inhibit-agents ») :
le reste du fichier est conservé tel quel. Sauvegarde horodatée avant toute
modification, écriture atomique, et refus de toucher à un fichier invalide.
"""
import json
import os
import re
import shutil
import sys
import tempfile
import time

EVENT = "UserPromptSubmit"
OURS = re.compile(r"(^|/)hook-inhibit-agents[\"']?\s*$")


def is_ours(h):
    return (isinstance(h, dict) and h.get("type") == "command"
            and bool(OURS.search(str(h.get("command", "")).strip())))


def load(path):
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as f:
        text = f.read()
    if not text.strip():
        return {}
    try:
        data = json.loads(text)
    except ValueError as e:
        sys.exit(f"{path} n'est pas du JSON valide ({e}) : rien n'a été modifié.")
    if not isinstance(data, dict):
        sys.exit(f"{path} ne contient pas un objet JSON : rien n'a été modifié.")
    return data


def save(path, data):
    if os.path.exists(path):
        backup = base = f"{path}.bak-{time.strftime('%Y%m%d-%H%M%S')}"
        n = 1
        while os.path.exists(backup):  # deux sauvegardes dans la même seconde
            n += 1
            backup = f"{base}-{n}"
        shutil.copy2(path, backup)
        print(f"sauvegarde : {backup}")
    d = os.path.dirname(path) or "."
    os.makedirs(d, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".settings-", suffix=".json", dir=d)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")
    if os.path.exists(path):
        shutil.copymode(path, tmp)
    os.replace(tmp, path)


def main():
    if len(sys.argv) < 3 or sys.argv[1] not in ("add", "remove"):
        sys.exit(__doc__)
    mode, path = sys.argv[1], sys.argv[2]
    data = load(path)
    hooks = data.get("hooks", {})
    if not isinstance(hooks, dict):
        sys.exit(f"« hooks » de {path} n'est pas un objet : rien n'a été modifié.")
    groups = hooks.get(EVENT, [])
    if not isinstance(groups, list):
        sys.exit(f"« hooks.{EVENT} » de {path} n'est pas une liste : rien n'a été modifié.")

    if mode == "add":
        cmd = sys.argv[3]
        found = changed = False
        for g in groups:
            for h in (g.get("hooks") or []) if isinstance(g, dict) else []:
                if is_ours(h):
                    found = True
                    if h.get("command") != cmd:
                        h["command"] = cmd
                        changed = True
        if not found:
            groups.append({"hooks": [{"type": "command", "command": cmd, "timeout": 10}]})
            changed = True
        if not changed:
            print(f"hook déjà présent dans {path} : rien à changer")
            return
        hooks[EVENT] = groups
        data["hooks"] = hooks
        save(path, data)
        print(f"hook {'mis à jour' if found else 'ajouté'} dans {path}")
        return

    # remove
    kept, removed = [], 0
    for g in groups:
        if isinstance(g, dict) and isinstance(g.get("hooks"), list):
            before = len(g["hooks"])
            g["hooks"] = [h for h in g["hooks"] if not is_ours(h)]
            removed += before - len(g["hooks"])
            if not g["hooks"]:
                continue
        kept.append(g)
    if not removed:
        print(f"aucun hook anti-veille dans {path} : rien à retirer")
        return
    if kept:
        hooks[EVENT] = kept
    else:
        hooks.pop(EVENT, None)
    if hooks:
        data["hooks"] = hooks
    else:
        data.pop("hooks", None)
    save(path, data)
    print(f"hook retiré de {path}")


if __name__ == "__main__":
    main()

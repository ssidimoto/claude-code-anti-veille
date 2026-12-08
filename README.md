# claude-code-anti-veille

Empêche un PC Linux de se mettre en veille, **même capot fermé**, tant que des
sessions [Claude Code](https://code.claude.com) travaillent. Le blocage s'arrête
tout seul environ une minute après la fin du travail.

Exemple : tu demandes à Claude de lancer un entraînement de 3 h, tu fermes le
capot et tu pars. Le portable reste éveillé jusqu'à la fin, puis se remet à
dormir normalement.

> Projet personnel, **non officiel**, sans lien avec Anthropic. Il lit des
> fichiers internes non documentés de Claude Code : une mise à jour de Claude
> Code peut le casser.

## Pour quel système

| | |
|---|---|
| **Requis** | Linux avec systemd et logind (`systemd-inhibit`, `systemd-run --user`, systemd ≥ 236), Python 3, Claude Code en ligne de commande |
| **Testé sur** | Ubuntu 24.04, GNOME, systemd 255, Python 3.12, Claude Code 2.1.337 |
| **Non testé** | autres environnements de bureau (KDE Plasma, XFCE…), qui gèrent parfois le capot eux-mêmes |
| **Pas compatible** | macOS, Windows, WSL |

## Installation

```bash
git clone https://github.com/ssidimoto/claude-code-anti-veille.git
cd claude-code-anti-veille
./install.sh
```

Le script :
- copie deux scripts dans `~/.local/bin` (ou dans `BIN_DIR=/autre/dossier ./install.sh`) ;
- ajoute un hook `UserPromptSubmit` dans `~/.claude/settings.json`, sans toucher au reste du fichier et après en avoir fait une sauvegarde.

Le relancer ne crée pas de doublon. Les nouvelles sessions Claude Code utilisent
le hook tout de suite. Dans une session déjà ouverte, tape `/hooks` une fois ou
redémarre-la.

## Utilisation

Il n'y a rien à faire : chaque message envoyé à Claude pose le verrou s'il ne
l'est pas déjà, et le verrou s'enlève tout seul.

Commandes utiles :

```bash
systemd-inhibit --list | grep claude-agents    # le verrou est-il posé ?
systemctl --user stop inhibit-agents           # l'enlever tout de suite
journalctl --user -u inhibit-agents            # ce que le script a vu et quand il a relâché
~/.local/bin/attendre-agents --once            # qui travaille en ce moment, et pourquoi
```

Exemple de `--once` :

```
TRAVAIL  status=busy   job=- ← status=busy mon-projet [interactive/12345]
TRAVAIL  status=idle   job=done/idle ← 1 tâche(s) local_agent recherche [a1b2c3d4/23456]
repos    status=idle   job=None     notes [interactive/34567]
```

Options de `attendre-agents` : `--grace` (secondes sans travail avant de
relâcher, 60 par défaut) et `--interval` (secondes entre deux lectures, 10 par
défaut).

## Comment ça marche

1. Le **hook** `hook-inhibit-agents` se déclenche à chaque message envoyé à Claude Code.
2. Si le verrou n'est pas déjà posé, il lance l'unité systemd utilisateur **`inhibit-agents`**.
3. Cette unité lance **`systemd-inhibit --what=idle:sleep:handle-lid-switch --mode=block`**, qui bloque la veille automatique, la veille et la réaction à la fermeture du capot.
4. À l'intérieur, **`attendre-agents`** relit toutes les 10 s l'état de toutes les sessions Claude Code. Il s'arrête 60 s après que plus aucune ne travaille, et le verrou tombe avec lui.

Une session compte comme « au travail » si :

| Fichier | Signal |
|---|---|
| `~/.claude/sessions/<pid>.json` | `status` = `busy` (un tour est en cours, ou un sous-agent de fond tourne) ou `shell` (une commande de fond tourne) |
| `~/.claude/jobs/<id>/state.json` (agents en arrière-plan) | `tempo` = `active`, ou des tâches en cours (`inFlight.tasks` > 0), ou un réveil de `/loop` prévu (`inFlight.wake`) |

Une seule unité couvre toutes les sessions en parallèle. Il n'y a pas de hook
`Stop` : il ne se déclenche pas sur une interruption avec Échap, et il couperait
le verrou pendant les tâches de fond.

## Limites

- **Pas de durée maximale** : une commande de fond oubliée (un serveur de dev,
  par exemple) garde le PC éveillé tant qu'elle tourne.
- **Une fois le verrou tombé**, seul un nouveau message tapé le relance. Une
  session qui redémarre toute seule (réveil de `/loop`, tâche programmée) ne le
  reprend pas.
- **Non vérifié** : un `/loop`, une surveillance (Monitor), un workflow ou un
  coéquipier dans une session de terminal. Un `/loop` y est probablement
  « idle » entre deux réveils, donc non compté. Pour les longues boucles,
  préfère un agent en arrière-plan : son réveil prévu garde le verrou.
- **Capot fermé, le PC reste allumé** : il consomme quelques watts et chauffe
  dans un sac.

## Désinstallation

```bash
./uninstall.sh
```

Le script retire uniquement ce hook de `~/.claude/settings.json` (après une
sauvegarde), arrête le verrou et supprime les deux scripts.

## Fichiers

| Fichier | Rôle |
|---|---|
| `bin/hook-inhibit-agents` | le hook : lance le verrou s'il n'est pas posé (silencieux, ne bloque jamais le message) |
| `bin/attendre-agents` | surveille les sessions et s'arrête quand plus rien ne travaille |
| `lib/reglages_hook.py` | ajoute ou retire le hook dans `settings.json` |
| `install.sh`, `uninstall.sh` | installation, désinstallation |

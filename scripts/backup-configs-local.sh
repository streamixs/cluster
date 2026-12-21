#!/usr/bin/env bash
#
# Copie locale (sur le poste qui lance le script) des volumes de config des
# apps media, hors MinIO. Pensé pour la campagne d'upgrade Longhorn : ces
# volumes ne sont pas dans le RecurringJob critical-daily, faute de place.
#
# Usage :
#   scripts/backup-configs-local.sh [dossier-destination]
#
# Par défaut : ~/backups/streamixs/configs-<date>. Une archive .tar.gz par app.
# La copie se fait à chaud via `kubectl exec ... tar` : les *arr et Plex
# gardent aussi leurs propres sauvegardes de base dans leur config (dossiers
# Backups/), incluses dans l'archive, qui servent de copie cohérente si la
# base SQLite principale était en cours d'écriture.
#
# Restore d'une app (pod démarré, app arrêtée côté UI si possible) :
#   kubectl -n media exec -i deploy/<app> -- tar xzf - -C <chemin> < <app>.tar.gz
#   kubectl -n media rollout restart deploy/<app>
set -euo pipefail
# Pas de glob : les `?` des exclusions Plex doivent rester littéraux.
set -f

KUBECONFIG="${KUBECONFIG:-$HOME/.talos/kubeconfig-prod}"
export KUBECONFIG
NS=media
DEST="${1:-$HOME/backups/streamixs/configs-$(date +%Y%m%d-%H%M)}"
mkdir -p "$DEST"

# deployment|chemin dans le conteneur|exclusions (séparées par des espaces)
APPS=(
  "sonarr|/config|logs MediaCover"
  "radarr|/config|logs MediaCover"
  "lidarr|/config|logs MediaCover"
  "prowlarr|/config|logs"
  "tautulli|/config|logs cache"
  "jellyseerr|/app/config|logs"
  "plex|/config|Library/Application?Support/Plex?Media?Server/Cache Library/Application?Support/Plex?Media?Server/Crash?Reports Library/Application?Support/Plex?Media?Server/Logs"
  "qbittorrent|/config|"
  "qbittorrent-seed|/config|"
  "autobrr|/config|"
  "qui|/config|"
  "cmdarr|/app/data|"
  "mixarr|/data|"
)

# Archive gzip d'un dossier vers stdout, en Python pur.
PY_TAR='import sys, tarfile
t = tarfile.open(fileobj=sys.stdout.buffer, mode="w|gz")
t.add(sys.argv[1], arcname=".")
t.close()'

failed=()
for entry in "${APPS[@]}"; do
  IFS='|' read -r app path excludes <<<"$entry"
  out="$DEST/$app.tar.gz"
  args=()
  for e in $excludes; do
    # `?` remplace les espaces dans les chemins Plex.
    args+=("--exclude=./${e//\?/ }")
  done
  printf '==> %-18s %s -> %s\n' "$app" "$path" "$out"
  # GNU tar sort en 1 si un fichier change pendant la lecture (logs, base
  # ouverte) : on juge sur l'archive produite, pas sur le code retour.
  # `${args[@]+...}` : le bash 3.2 de macOS traite un tableau vide comme
  # non défini sous `set -u`.
  kubectl -n "$NS" exec "deploy/$app" -- tar czf - -C "$path" ${args[@]+"${args[@]}"} . >"$out" 2>/dev/null || true
  if ! { [ -s "$out" ] && tar tzf "$out" >/dev/null 2>&1; }; then
    # Repli pour les images sans tar (cmdarr) : module tarfile de Python.
    # Les exclusions ne s'appliquent pas ici (seules les apps sans
    # exclusion sont concernées aujourd'hui).
    echo "    tar absent, essai avec Python"
    kubectl -n "$NS" exec "deploy/$app" -- sh -c \
      'exec "$(command -v python3 || command -v python)" -c "$0" "$1"' \
      "$PY_TAR" "$path" >"$out" 2>/dev/null || true
  fi
  if [ -s "$out" ] && tar tzf "$out" >/dev/null 2>&1; then
    printf '    OK (%s)\n' "$(du -h "$out" | cut -f1)"
  else
    echo "    ECHEC : pod absent, tar indisponible ou archive illisible"
    failed+=("$app")
  fi
done

echo
echo "Archives dans $DEST"
if [ "${#failed[@]}" -gt 0 ]; then
  echo "A reprendre à la main : ${failed[*]}"
  exit 1
fi

#!/bin/sh
#
# Copie hors site chiffree (rclone crypt) vers un stockage S3.
#
#   offsite-sync.sh minio    bucket MinIO des backups -> vault:minio
#   offsite-sync.sh photos   originaux Immich (NFS)   -> vault:photos
#
# Noms et contenus sont chiffres avant l'envoi. Un fichier supprime a la
# source est aussi retire de la copie, mais le bucket garde l'ancienne version
# 30 jours (regle de cycle de vie) : une suppression par erreur se rattrape.
set -eu

target="${1:?usage: offsite-sync.sh minio|photos}"

die() {
  echo "ERREUR: $*" >&2
  exit 1
}

case "$OFFSITE_BUCKET" in
  "" | A_REMPLACER)
    die "secret offsite-credentials pas encore rempli (scripts/offsite-secret.sh)"
    ;;
esac

# rclone attend les mots de passe sous leur forme "obscure". Le Secret garde
# la valeur en clair, la seule utile pour un restore.
RCLONE_CONFIG_VAULT_PASSWORD="$(printf '%s' "$OFFSITE_CRYPT_PASSWORD" | rclone obscure -)"
RCLONE_CONFIG_VAULT_PASSWORD2="$(printf '%s' "$OFFSITE_CRYPT_SALT" | rclone obscure -)"
RCLONE_CONFIG_VAULT_REMOTE="offsite:$OFFSITE_BUCKET"
export RCLONE_CONFIG_VAULT_PASSWORD RCLONE_CONFIG_VAULT_PASSWORD2 RCLONE_CONFIG_VAULT_REMOTE

# Une source vide (export NFS vide, bucket recree) ne doit jamais vider la
# copie. En complement, --max-delete arrete le job sur une purge massive.
case "$target" in
  minio)
    src="silo:$MINIO_BUCKET"
    for prefix in cnpg etcd longhorn; do
      [ -n "$(rclone lsf "$src/$prefix")" ] || die "$src/$prefix est vide, absent ou inaccessible"
    done
    # Rotation normale : WAL des trois bases et blocs Longhorn expires.
    max_delete="${MAX_DELETE:-5000}"
    set --
    ;;
  photos)
    src="/photos"
    # Immich pose un fichier .immich dans chaque dossier, meme sans photo.
    [ -n "$(find "$src/upload" "$src/library" -type f ! -name .immich 2>/dev/null | head -n 1)" ] \
      || die "aucun original dans $src/upload ni $src/library"
    max_delete="${MAX_DELETE:-1000}"
    # Vignettes et videos transcodees : Immich les regenere apres un restore.
    set -- --exclude "/thumbs/**" --exclude "/encoded-video/**"
    ;;
  *)
    die "cible inconnue: $target"
    ;;
esac

echo "==> $src -> vault:$target"
rclone sync "$src" "vault:$target" "$@" \
  --max-delete "$max_delete" \
  --fast-list \
  --checkers 16 \
  --transfers 4 \
  --stats 10m \
  --stats-one-line \
  --stats-log-level NOTICE
echo "==> Copie terminee"

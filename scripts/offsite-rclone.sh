#!/usr/bin/env bash
#
# Lance rclone sur la copie hors site, avec les identifiants du Secret SOPS.
# Il suffit du depot, de la cle age, de sops et de rclone : aucun acces au
# cluster ni au lab n'est necessaire.
#
#   scripts/offsite-rclone.sh lsd vault:                       # test d'acces
#   scripts/offsite-rclone.sh size vault:photos
#   scripts/offsite-rclone.sh copy vault:minio/etcd ./restore  # restore
#
# `vault:` donne les fichiers en clair, `offsite:<bucket>` les objets chiffres.
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SECRET="$root/argocd/base/backup/secrets/offsite-credentials.yaml"
export SOPS_AGE_KEY_FILE="${SOPS_AGE_KEY_FILE:-$root/.config/age.agekey}"

get() { sops decrypt --extract "[\"stringData\"][\"$1\"]" "$SECRET"; }

bucket="$(get OFFSITE_BUCKET)"
[ "$bucket" != A_REMPLACER ] || { echo "ERREUR: lancer d'abord scripts/offsite-secret.sh"; exit 1; }
endpoint="$(get OFFSITE_ENDPOINT)"
region="$(get OFFSITE_REGION)"
key_id="$(get OFFSITE_ACCESS_KEY_ID)"
app_key="$(get OFFSITE_SECRET_ACCESS_KEY)"
password="$(get OFFSITE_CRYPT_PASSWORD | rclone obscure -)"
salt="$(get OFFSITE_CRYPT_SALT | rclone obscure -)"

export RCLONE_CONFIG_OFFSITE_TYPE=s3
export RCLONE_CONFIG_OFFSITE_PROVIDER=Other
export RCLONE_CONFIG_OFFSITE_FORCE_PATH_STYLE=true
export RCLONE_CONFIG_OFFSITE_NO_CHECK_BUCKET=true
export RCLONE_CONFIG_OFFSITE_ENDPOINT="$endpoint"
export RCLONE_CONFIG_OFFSITE_REGION="$region"
export RCLONE_CONFIG_OFFSITE_ACCESS_KEY_ID="$key_id"
export RCLONE_CONFIG_OFFSITE_SECRET_ACCESS_KEY="$app_key"
export RCLONE_CONFIG_VAULT_TYPE=crypt
export RCLONE_CONFIG_VAULT_REMOTE="offsite:$bucket"
export RCLONE_CONFIG_VAULT_PASSWORD="$password"
export RCLONE_CONFIG_VAULT_PASSWORD2="$salt"

exec rclone "$@"

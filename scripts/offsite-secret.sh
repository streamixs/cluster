#!/usr/bin/env bash
#
# Remplit le Secret SOPS de la copie hors site (docs/offsite-backup.md).
#
# La cle de chiffrement est generee au premier passage puis conservee : une
# rotation de la cle S3 ne doit jamais rendre la copie existante illisible.
#
# Prerequis : sops, openssl, .config/age.agekey
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."
SECRET="argocd/base/backup/secrets/offsite-credentials.yaml"
export SOPS_AGE_KEY_FILE="${SOPS_AGE_KEY_FILE:-.config/age.agekey}"

[ -f "$SOPS_AGE_KEY_FILE" ] || { echo "ERREUR: cle age absente ($SOPS_AGE_KEY_FILE)"; exit 1; }

current() { sops decrypt --extract "[\"stringData\"][\"$1\"]" "$SECRET"; }

# Sans lecture possible du secret actuel, on s'arrete : continuer remplacerait
# la cle de chiffrement en place.
password="$(current OFFSITE_CRYPT_PASSWORD)"
salt="$(current OFFSITE_CRYPT_SALT)"
[ -n "$password" ] && [ -n "$salt" ] || { echo "ERREUR: $SECRET illisible"; exit 1; }

read -rp "Endpoint S3 (ex. s3.eu-central-003.backblazeb2.com) : " endpoint
read -rp "Nom du bucket : " bucket
read -rp "keyID : " key_id
read -rsp "applicationKey (saisie masquee) : " app_key
echo

endpoint="${endpoint#https://}"
endpoint="${endpoint%/}"
case "$endpoint" in
  s3.*.backblazeb2.com)
    region="${endpoint#s3.}"
    region="${region%.backblazeb2.com}"
    ;;
  *)
    read -rp "Region S3 (auto pour R2) : " region
    ;;
esac
for value in "$endpoint" "$bucket" "$key_id" "$app_key" "$region"; do
  [ -n "$value" ] || { echo "ERREUR: valeur vide, rien n'est modifie"; exit 1; }
done

generated=0
if [ "$password" = A_REMPLACER ]; then
  password="$(openssl rand -hex 32)"
  salt="$(openssl rand -hex 32)"
  generated=1
fi

q() { printf "'%s'" "$(printf '%s' "$1" | sed "s/'/''/g")"; }

# Le clair ne passe que par un tube, jamais par le disque.
tmp="$(mktemp)"
trap 'rm -f "$tmp"' EXIT
sops encrypt --filename-override "$SECRET" --input-type yaml --output-type yaml /dev/stdin >"$tmp" <<YAML
apiVersion: v1
kind: Secret
metadata:
  name: offsite-credentials
  namespace: backup
type: Opaque
stringData:
  OFFSITE_ENDPOINT: $(q "https://$endpoint")
  OFFSITE_REGION: $(q "$region")
  OFFSITE_BUCKET: $(q "$bucket")
  OFFSITE_ACCESS_KEY_ID: $(q "$key_id")
  OFFSITE_SECRET_ACCESS_KEY: $(q "$app_key")
  OFFSITE_CRYPT_PASSWORD: $(q "$password")
  OFFSITE_CRYPT_SALT: $(q "$salt")
YAML
grep -q 'ENC\[AES256_GCM' "$tmp" || { echo "ERREUR: chiffrement SOPS invalide"; exit 1; }
cat "$tmp" >"$SECRET"
echo "==> $SECRET rempli et chiffre."

if [ "$generated" = 1 ]; then
  echo
  echo "Cle de chiffrement de la copie, a garder dans ton gestionnaire de mots de passe :"
  echo "  password : $password"
  echo "  salt     : $salt"
fi

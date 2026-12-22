# Scripts d'exploitation

## `scripts/rotate-argocd-password.sh`

Génère un nouveau mot de passe admin ArgoCD, met à jour `argocd-secret` et
redémarre `argocd-server`.

Prérequis : `kubectl`, `htpasswd` (`apache2-utils`), `openssl`.

```bash
KUBECONFIG=~/.talos/kubeconfig-prod ./scripts/rotate-argocd-password.sh
```

Le script affiche le nouveau mot de passe une seule fois. Le stocker dans un
gestionnaire de mots de passe, puis supprimer `argocd-initial-admin-secret`.

## `scripts/rotate-sops-key.sh`

Génère une nouvelle clé age, met à jour `.sops.yaml`, re-chiffre les fichiers
SOPS, remplace `.config/age.agekey` et met à jour le secret `sops-age` dans
ArgoCD.

Prérequis : `age`, `sops`, `kubectl`.

```bash
KUBECONFIG=~/.talos/kubeconfig-prod ./scripts/rotate-sops-key.sh
```

Points d'attention :

- faire un backup de l'ancienne clé et du state Terraform avant,
- le script modifie `.sops.yaml` avant de re-chiffrer : ne pas l'interrompre,
- après rotation, vérifier que tous les fichiers sont déchiffrables,
- purger l'ancienne clé du state Terraform et des backups,
- commiter `.sops.yaml` + les fichiers re-chiffrés.

## `scripts/backup-configs-local.sh`

Copie locale, sur le poste qui lance le script, des volumes de config des apps
media (*arr, Plex, Jellyseerr, qBittorrent, autobrr, qui, cmdarr, mixarr).
Ces volumes ne sont pas dans le RecurringJob Longhorn `critical-daily` faute
de place sur MinIO : le script sert de filet avant une opération risquée sur
Longhorn (upgrade, maintenance de nœud).

```bash
scripts/backup-configs-local.sh                # ~/backups/streamixs/configs-<date>
scripts/backup-configs-local.sh /Volumes/USB   # autre destination
```

Une archive `.tar.gz` par app, copiée à chaud via `kubectl exec ... tar`. Les
caches, logs et `MediaCover` sont exclus (Plex : `Cache`, `Logs`,
`Crash Reports`). Le restore est décrit en tête du script.

## `make secret-edit`

Édite un secret SOPS en place.

```bash
make secret-edit FILE=argocd/base/securo/secrets/securo-secret.yaml
make secret-keys FILE=argocd/base/securo/secrets/securo-secret.yaml
```

## `scripts/offsite-secret.sh` et `scripts/offsite-rclone.sh`

Remplissage du Secret de la copie hors site, puis accès à cette copie depuis le
Mac (contrôle et restore). Voir [`offsite-backup.md`](offsite-backup.md).

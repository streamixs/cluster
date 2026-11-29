# Backup et restore

## État actuel

Depuis le 2026-11-29, les données critiques sont sauvegardées vers un MinIO
externe au cluster (silo Proxmox) :

| Donnée | Mécanisme | Fréquence | Rétention | État |
|---|---|---|---|---|
| DB Immich | CNPG `barmanObjectStore` | quotidien 02:30 + WAL continu | 14 j | automatisé |
| DB Securo | CNPG `barmanObjectStore` | quotidien 03:00 + WAL continu | 14 j | automatisé |
| `hermes-data` | Longhorn `RecurringJob` | quotidien 03:00 | 7 backups | automatisé |
| `securo-attachments` | Longhorn `RecurringJob` | quotidien 03:00 | 7 backups | automatisé |
| etcd | `talos-backup` CronJob | quotidien 03:30 | 14 j | automatisé |
| Photos / médias NFS | snapshots TrueNAS | à définir | à définir | **non couvert** |
| Configs Plex / *arr | non sauvegardées | — | — | reconstruisibles |
| Prometheus / Loki | non sauvegardés | — | — | métriques/logs |

Le bucket MinIO est `streamixs-backups` sur `192.168.1.7:9000`
(console `http://192.168.1.7:9001`). Le disque fait 48 Go et peut être
agrandi. Préfixes utilisés :

- `cnpg/` : base backups + WAL CNPG ;
- `longhorn/` : backups de volumes Longhorn ;
- `etcd/` : snapshots etcd compressés zstd et chiffrés age.

> La clé MinIO dédiée a été créée avec une policy large (`readwrite`) : elle
> peut lister tous les buckets et en créer. La restreindre au bucket
> `streamixs-backups` est recommandé dès que possible.

> Le silo est sur le **même hôte Proxmox** que TrueNAS. Il protège contre une
> erreur humaine, une corruption ou une panne du cluster, mais pas contre la
> perte de l’hôte Proxmox. Une copie hors Proxmox reste nécessaire (phase 2).

## Ce qui n’est pas encore couvert

- **Photos et médias** : ~11 To sur NFS. Il faut des snapshots ZFS et de la
  réplication sur TrueNAS, pas un backup dans les 48 Go.
- **Configs Plex / *arr** : reconstruisibles, exclues volontairement pour
  préserver l’espace du silo.
- **Copie offsite** : à ajouter (R2/B2, disque USB ou autre machine).
- **Clé age offline** : la clé privée doit être copiée dans un gestionnaire de
  mots de passe ou sur un support hors ligne. Elle ne doit **jamais** être
  stockée sur le silo.

## RPO / RTO

| Donnée | RPO cible | RTO cible |
|---|---|---|
| DB Immich / Securo | ~0 (WAL archivé) | 15–30 min |
| Hermes / attachments Securo | 24 h | 10–30 min |
| etcd | 24 h | 30–60 min |
| Photos / médias | 24 h (à mettre en place) | selon volume |

Ces valeurs sont des cibles ; les RTO réels seront mesurés lors des tests de
restore.

## Architecture

```text
Cluster Kubernetes                     Silo Proxmox 192.168.1.7
┌──────────────────────────┐           ┌──────────────────────────┐
│ CNPG immich-db/securo-db │──S3──────▶│ MinIO :9000              │
│ Longhorn critical PVCs   │──S3──────▶│ bucket streamixs-backups │
│ CronJob talos-backup     │──S3──────▶│ 48 Go, extensible        │
└──────────────────────────┘           └──────────────────────────┘
```

### CNPG

Chaque cluster (`immich-db`, `securo-db`) a :

- `spec.backup.barmanObjectStore` vers `s3://streamixs-backups/cnpg` ;
- `retentionPolicy: "14d"` ;
- un `ScheduledBackup` quotidien avec `immediate: true` ;
- un Secret SOPS `minio-backup-credentials` dans son namespace.

Le WAL est archivé en continu, ce qui permet une restauration à un instant
précis dans la fenêtre de rétention.

### Longhorn

- Backup target : `s3://streamixs-backups@us-east-1/longhorn`.
- Secret `longhorn-minio-backup-credentials` dans `longhorn-system`.
- `RecurringJob/critical-daily` : backup quotidien, `retain: 7`.
- PVC rattachés via les labels :
  - `recurring-job.longhorn.io/source: enabled`
  - `recurring-job.longhorn.io/critical-daily: enabled`
- PVC concernés : `hermes/hermes-data`, `securo/securo-attachments`.

### etcd

Le CronJob `backup/etcd-snapshot` utilise l’image officielle
`ghcr.io/siderolabs/talos-backup` :

1. snapshot etcd via l’API Talos ;
2. compression zstd ;
3. chiffrement age avec la clé **publique** du repo ;
4. upload vers `s3://streamixs-backups/etcd/` ;
5. nettoyage des objets de plus de 14 jours via `rclone`.

Le pod monte un certificat Talos limité au rôle `os:etcd:backup` ; il n’a pas
les droits admin. Le certificat est valable 1 an (expiration 2027-11-29) et
doit être renouvelé avant échéance.

## Vérifications courantes

```bash
# Backups CNPG
kubectl --kubeconfig ~/.talos/kubeconfig-prod -n immich get backups
kubectl --kubeconfig ~/.talos/kubeconfig-prod -n securo get backups

# Backups Longhorn
kubectl --kubeconfig ~/.talos/kubeconfig-prod -n longhorn-system get backups.longhorn.io
kubectl --kubeconfig ~/.talos/kubeconfig-prod -n longhorn-system get recurringjobs.longhorn.io

# CronJob etcd
kubectl --kubeconfig ~/.talos/kubeconfig-prod -n backup get cronjob,jobs
kubectl --kubeconfig ~/.talos/kubeconfig-prod -n backup create job \
  --from=cronjob/etcd-snapshot etcd-snapshot-manual
```

Lister les objets MinIO avec `mc` ou la console :

```bash
mc alias set silo http://192.168.1.7:9000 "$MINIO_ACCESS_KEY" "$MINIO_SECRET_KEY"
mc ls --recursive silo/streamixs-backups
```

## Restore CNPG

Toujours restaurer dans un namespace scratch, jamais directement sur la prod.

1. Copier le Secret de credentials dans le namespace de restore (ou le
   recréer depuis SOPS).
2. Créer un Cluster avec un `externalClusters` pointant vers le bucket :

```yaml
apiVersion: postgresql.cnpg.io/v1
kind: Cluster
metadata:
  name: immich-db-restore
  namespace: restore-test
spec:
  instances: 1
  imageName: tensorchord/cloudnative-vectorchord:17
  storage:
    size: 10Gi
    storageClass: longhorn
  bootstrap:
    recovery:
      source: origin
  externalClusters:
    - name: origin
      barmanObjectStore:
        destinationPath: s3://streamixs-backups/cnpg
        serverName: immich-db
        endpointURL: http://192.168.1.7:9000
        s3Credentials:
          accessKeyId:
            name: minio-backup-credentials
            key: ACCESS_KEY_ID
          secretAccessKey:
            name: minio-backup-credentials
            key: SECRET_ACCESS_KEY
          region:
            name: minio-backup-credentials
            key: AWS_REGION
```

3. Vérifier `Cluster in healthy state`, puis tester une requête applicative.
4. Supprimer le namespace `restore-test` après le test.

Pour restaurer un backup précis, utiliser `bootstrap.recovery.backup.name`
avec le nom du `Backup` CNPG.

## Restore Longhorn

Depuis l’UI Longhorn :

1. `Backup` → choisir le backup du volume ;
2. `Restore` → créer un nouveau volume/PVC ;
3. monter le PVC dans un pod de test et vérifier les fichiers.

En GitOps, on peut créer une StorageClass temporaire avec
`fromBackup: s3://streamixs-backups@us-east-1/longhorn?backup=<backup>` puis
un PVC qui l’utilise. Ne pas réutiliser le PVC de prod.

## Restore etcd

Le snapshot doit être déchiffré avec la clé age privée, puis décompressé :

```bash
age -d -i .config/age.agekey -o etcd.snap.zst prod-<timestamp>.snap.zst.age
zstd -d etcd.snap.zst -o etcd.snap
```

La restauration etcd se fait sur un control plane neuf avec la procédure
Talos `talosctl bootstrap --recover-from etcd.snap`. **Ne jamais tester cette
procédure sur le cluster de prod.** Utiliser un cluster jetable.

## Rotation des credentials MinIO

1. Créer une nouvelle access key dans la console MinIO.
2. Mettre à jour `.config/minio-backup.env` (gitignored).
3. Régénérer les quatre Secrets SOPS :
   - `argocd/base/backup/secrets/minio-backup-credentials.yaml`
   - `argocd/base/immich/postgres/secrets/minio-backup-credentials.yaml`
   - `argocd/base/securo/postgres/secrets/minio-backup-credentials.yaml`
   - `argocd/apps/longhorn/secrets/minio-backup-credentials.yaml`
4. PR + sync ArgoCD.
5. Supprimer l’ancienne clé MinIO.

## Renouvellement du certificat Talos etcd

```bash
talosctl --context streamixs --endpoints 192.168.1.30 --nodes 192.168.1.30 \
  config new --roles=os:etcd:backup --crt-ttl=8760h .config/etcd-backup-talosconfig
```

Puis régénérer le Secret SOPS
`argocd/base/backup/secrets/etcd-backup-talosconfig.yaml` et pousser une PR.

## Règles

- Ne jamais commiter `backups/`, `*.snapshot`, un state Terraform ou un
  fichier de credentials en clair.
- Ne jamais tester une restauration sur les données de prod.
- Un backup non testé n’est pas un backup.
- La clé age privée reste hors ligne et n’est jamais montée dans le cluster.

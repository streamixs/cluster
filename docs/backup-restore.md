# Backup et restore

## État actuel

Depuis le 2026-11-29, les données critiques sont sauvegardées vers un MinIO
externe au cluster (silo Proxmox). NetBox a été ajouté au périmètre en
décembre 2026.

| Donnée | Mécanisme | Fréquence | Rétention | État |
|---|---|---|---|---|
| DB Immich | CNPG `barmanObjectStore` | quotidien 02:30 + WAL continu | 14 j | automatisé, testé |
| DB Securo | CNPG `barmanObjectStore` | quotidien 03:00 + WAL continu | 14 j | automatisé, testé |
| DB NetBox | CNPG `barmanObjectStore` | quotidien 02:45 + WAL continu | 14 j | automatisé, restore non testé |
| DB CrowdSec | aucun `ScheduledBackup` | — | — | non couvert, données reconstructibles |
| `hermes-data` | Longhorn `RecurringJob` | quotidien 03:00 | 7 backups | automatisé, testé |
| `securo-attachments` | Longhorn `RecurringJob` | quotidien 03:00 | 7 backups | automatisé, testé (volume vide) |
| `crowdsec-web-ui-data` | Longhorn `RecurringJob` | quotidien 03:00 | 7 backups | automatisé |
| etcd | `talos-backup` CronJob | quotidien 03:30 | 14 j | automatisé, snapshot testé |
| Photos Immich | copie hors site `offsite-photos` | quotidien 05:00 | miroir + 30 j | automatisé, relu par échantillon |
| Médias NFS | snapshots TrueNAS | à définir | à définir | **non couvert** |
| Configs Plex / *arr | non sauvegardées | — | — | reconstruisibles |
| Prometheus / Loki | non sauvegardés | — | — | métriques/logs |

### Tests effectués (2026-11-30)

- **etcd** : snapshot 69 210 144 octets, chiffré age + compressé zstd
  (8 185 995 octets), déchiffrement et `zstd -t` OK.
- **CNPG** : backups `immich-db` et `securo-db` complétés ; restore Immich dans
  un namespace scratch : 86 tables, 37 441 assets, 2 users, 4 albums et
  2 961 persons. Le backup NetBox est vérifié par son état `completed`, pas
  encore par un restore.
- **Longhorn** : backup + restore de `hermes-data` : 17 263 fichiers,
  `.env` et `.hermes` présents. `securo-attachments` est vide (seulement
  `lost+found`), le restore est donc trivial.
- **Securo** : la CiliumNetworkPolicy `securo-db` autorise
  `192.168.1.7:9000` ; le WAL archiving est repassé au vert et le backup a
  terminé en 21 s.
- **Reste à faire** : restore etcd sur un cluster jetable, restore NetBox,
  restore depuis la copie hors site, snapshots TrueNAS.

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
> perte de l’hôte Proxmox. C'est le rôle de la copie hors site chiffrée, voir
> [`offsite-backup.md`](offsite-backup.md).

## Ce qui n’est pas encore couvert

- **Photos et médias** : pas de snapshots ZFS sur TrueNAS. Les photos (167 Go)
  partent hors site, les médias ne sont pas copiés.
- **Configs Plex / *arr** : reconstruisibles, exclues volontairement pour
  préserver l’espace du silo.
- **Copie hors site** : restore complet à tester depuis la copie, voir
  [`offsite-backup.md`](offsite-backup.md).
- **Clé age** : copiée hors ligne. Elle ne doit **jamais** être
  stockée sur le silo.
- **NetBox** : le backup CNPG existe mais le restore n'a pas été testé.
- **CrowdSec** : la base CNPG n'a pas de `ScheduledBackup`. Les décisions et
  alertes sont reconstructibles ; acter explicitement ce choix ou ajouter un
  backup.

## RPO / RTO

| Donnée | RPO cible | RTO cible |
|---|---|---|
| DB Immich / Securo / NetBox | ~0 (WAL archivé) | 15–30 min |
| Hermes / attachments Securo | 24 h | 10–30 min |
| etcd | 24 h | 30–60 min |
| CrowdSec | non couvert | reconstruction |
| Photos / médias | 24 h (à mettre en place) | selon volume |

Ces valeurs sont des cibles ; les RTO réels seront mesurés lors des tests de
restore.

## Architecture

```text
Cluster Kubernetes                     Silo Proxmox 192.168.1.7
┌──────────────────────────┐           ┌──────────────────────────┐
│ CNPG immich-db/securo-db │──S3──────▶│ MinIO :9000              │
│ CNPG netbox-db           │──S3──────▶│ bucket streamixs-backups │
│ Longhorn critical PVCs   │──S3──────▶│ 48 Go, extensible        │
│ CronJob talos-backup     │──S3──────▶│                          │
└──────────────────────────┘           └──────────────────────────┘
```

### CNPG

Chaque cluster sauvegardé (`immich-db`, `securo-db`, `netbox-db`) a :

- `spec.backup.barmanObjectStore` vers `s3://streamixs-backups/cnpg` ;
- `retentionPolicy: "14d"` ;
- un `ScheduledBackup` quotidien avec `immediate: true` ;
- un Secret SOPS `minio-backup-credentials` dans son namespace.

Le WAL est archivé en continu, ce qui permet une restauration à un instant
précis dans la fenêtre de rétention.

> Securo a une CiliumNetworkPolicy `securo-db` : elle doit autoriser l’egress
> vers MinIO (`192.168.1.7:9000`), sinon le WAL archiving et barman échouent en
> `Connect timeout`.

### Longhorn

- Backup target : `s3://streamixs-backups@us-east-1/longhorn`.
- Secret `longhorn-minio-backup-credentials` dans `longhorn-system`.
- `RecurringJob/critical-daily` : backup quotidien, `retain: 7`.
- PVC rattachés via les labels :
  - `recurring-job.longhorn.io/source: enabled`
  - `recurring-job.longhorn.io/critical-daily: enabled`
- PVC concernés : `hermes/hermes-data`, `securo/securo-attachments`,
  `crowdsec/crowdsec-web-ui-data`.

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
kubectl --kubeconfig ~/.talos/kubeconfig-prod -n immich get backups.postgresql.cnpg.io
kubectl --kubeconfig ~/.talos/kubeconfig-prod -n securo get backups.postgresql.cnpg.io
kubectl --kubeconfig ~/.talos/kubeconfig-prod -n netbox get backups.postgresql.cnpg.io
kubectl --kubeconfig ~/.talos/kubeconfig-prod -n crowdsec get backups.postgresql.cnpg.io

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

Les alertes `CNPGBackupTooOld`, `CNPGLastBackupFailed`,
`LonghornBackupFailed`, `EtcdBackupJobFailed` et `EtcdBackupStale` couvrent
les échecs et les retards de backup. Limite connue : `CNPGBackupTooOld` filtre
encore `namespace=~"immich|securo"` et ne couvre donc pas NetBox.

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
`fromBackup` puis un PVC qui l’utilise :

```yaml
apiVersion: storage.k8s.io/v1
kind: StorageClass
metadata:
  name: longhorn-restore-test
provisioner: driver.longhorn.io
parameters:
  numberOfReplicas: "2"
  staleReplicaTimeout: "30"
  fromBackup: "s3://streamixs-backups@us-east-1/longhorn?backup=<backup>&volume=<volume>"
---
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: hermes-restore
  namespace: restore-test
spec:
  accessModes: [ReadWriteOnce]
  storageClassName: longhorn-restore-test
  resources:
    requests:
      storage: 10Gi
```

Le PVC restore doit avoir une taille au moins égale à celle du volume
d’origine. Monter le PVC dans un pod de test et vérifier les fichiers avant
de supprimer le namespace et la StorageClass.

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

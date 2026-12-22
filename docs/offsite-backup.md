# Copie hors site

MinIO et TrueNAS tournent sur le même hôte Proxmox. Deux CronJobs du namespace
`backup` envoient chaque jour une copie chiffrée vers un stockage S3 externe
(Backblaze B2 par défaut).

| CronJob | Heure | Source | Destination |
|---|---|---|---|
| `offsite-minio` | 04:15 | bucket `streamixs-backups` (bases CNPG, etcd, Longhorn) | `vault:minio` |
| `offsite-photos` | 05:00 | `/mnt/data/photos`, en lecture seule | `vault:photos` |

- **Chiffrement** : `rclone crypt` chiffre le contenu et les noms de fichiers
  avant l'envoi. Backblaze ne voit que des objets illisibles.
- **Exclus** : `thumbs/` et `encoded-video/`, qu'Immich régénère, et
  `/mnt/data/media`, retéléchargeable.
- **Suppressions** : un fichier supprimé à la source l'est aussi dans la copie,
  mais B2 garde l'ancienne version 30 jours. La clé d'accès du cluster ne peut
  pas supprimer définitivement une version.
- **Garde-fous** : le job s'arrête si la source est vide, ou si plus de 5 000
  objets (backups) ou 1 000 fichiers (photos) disparaissent d'un coup.
- **Débit** : 2 Mio/s de 8 h à 23 h, sans limite la nuit (`RCLONE_BWLIMIT` dans
  `argocd/base/backup/configmap-offsite.yaml`).

## Mise en place

Sur le Mac, à la racine du dépôt :

```bash
brew install b2-tools rclone sops
```

1. Créer un compte sur <https://www.backblaze.com/sign-up/cloud-storage>. La
   **région se choisit à la création du compte** et ne change plus ensuite :
   prendre *EU Central*. Activer la double authentification.
2. Dans la console, *Application Keys* → *Generate New Master Application Key*,
   puis se connecter avec cette clé (la saisie de l'`applicationKey` est
   masquée) :

   ```bash
   b2 account authorize <keyID de la clé maître> > /dev/null
   ```

   - Garder `> /dev/null` : sans lui, la commande affiche l'`applicationKey` en
     clair. Ne jamais coller cette sortie dans un chat ou un ticket.
   - Il faut la **clé maître**. Une clé limitée à un bucket ne peut pas créer la
     clé du cluster : l'étape 4 échouerait avec `unauthorized`.

3. Créer le bucket privé, avec 30 jours d'historique. Le nom doit être unique
   chez Backblaze, d'où le suffixe :

   ```bash
   BUCKET="streamixs-offsite-$(openssl rand -hex 3)"; echo "$BUCKET"
   b2 bucket create \
     --lifecycle-rule '{"daysFromHidingToDeleting": 30, "daysFromUploadingToHiding": null, "fileNamePrefix": ""}' \
     "$BUCKET" allPrivate
   ```

   Contrôler que la règle est enregistrée (`"daysFromHidingToDeleting": 30`) :

   ```bash
   b2 bucket get "$BUCKET" | grep daysFromHidingToDeleting
   ```

4. Créer la clé du cluster, limitée à ce bucket et **sans `deleteFiles`** :

   ```bash
   b2 key create --bucket "$BUCKET" cluster-offsite \
     listAllBucketNames,listBuckets,listFiles,readFiles,writeFiles
   ```

   La commande affiche le `keyID` puis l'`applicationKey`, une seule fois.
5. Remplir le Secret SOPS. Le script demande l'endpoint (visible sur la page du
   bucket, par exemple `s3.eu-central-003.backblazeb2.com`), le bucket et la
   clé, puis génère la clé de chiffrement :

   ```bash
   scripts/offsite-secret.sh
   scripts/offsite-rclone.sh lsd vault:   # ne doit renvoyer aucune erreur
   ```

6. Commiter `argocd/base/backup/secrets/offsite-credentials.yaml`, merger, puis
   lancer le premier envoi sans attendre la nuit :

   ```bash
   export KUBECONFIG=~/.talos/kubeconfig-prod
   kubectl -n backup create job --from=cronjob/offsite-minio offsite-minio-manual
   kubectl -n backup logs -f job/offsite-minio-manual
   ```

7. Se déconnecter de la clé maître : `b2 account clear`.

## Clés à garder hors ligne

| Clé | Rôle |
|---|---|
| Clé age (`.config/age.agekey`) | ouvre le Secret SOPS, donc tout le reste, et les snapshots etcd |
| `password` et `salt` affichés par `offsite-secret.sh` | déchiffrent la copie sans le dépôt Git |

La clé age et le dépôt GitHub suffisent pour restaurer. Garder aussi
`password` et `salt` dans le gestionnaire de mots de passe couvre la perte du
dépôt. **Sans aucune de ces clés, la copie est irrécupérable**, Backblaze ne
peut rien y faire.

`offsite-secret.sh` peut être relancé pour changer de clé S3 : il conserve la
clé de chiffrement en place.

## Restore

`scripts/offsite-rclone.sh` accepte toutes les commandes `rclone` et n'a besoin
ni du cluster ni du lab.

```bash
# Voir ce qui est copié
scripts/offsite-rclone.sh size vault:minio
scripts/offsite-rclone.sh lsd vault:photos

# Test : un snapshot etcd, puis quelques photos
scripts/offsite-rclone.sh copy vault:minio/etcd ./restore/etcd --max-age 2d
scripts/offsite-rclone.sh copy vault:photos/upload ./restore/photos --max-transfer 200M
```

Pour le snapshot etcd, continuer avec la section « Restore etcd » de
[`backup-restore.md`](backup-restore.md). Ouvrir quelques photos pour vérifier
qu'elles sont lisibles, puis supprimer `./restore`.

**Perte complète de l'hôte Proxmox** :

1. Remonter un MinIO et un export NFS, puis y recopier `vault:minio` et
   `vault:photos` avec `scripts/offsite-rclone.sh copy`.
2. Restaurer les bases et volumes avec `backup-restore.md`, comme depuis le
   MinIO d'origine.
3. Dans Immich, relancer les jobs de génération des vignettes et de
   transcodage pour tous les fichiers.

**Fichier supprimé ou écrasé depuis moins de 30 jours** : relire la copie telle
qu'elle était à une date donnée.

```bash
RCLONE_S3_VERSION_AT=2026-12-20 scripts/offsite-rclone.sh ls vault:photos/upload
```

## Dépannage

```bash
kubectl -n backup get cronjob,jobs,pods -l app.kubernetes.io/component=offsite
kubectl -n backup logs -l app.kubernetes.io/component=offsite --tail=100
```

- `secret offsite-credentials pas encore rempli` : faire l'étape 5.
- `--max-delete threshold reached` : beaucoup de fichiers ont disparu de la
  source. Si c'est voulu, relancer une fois avec une limite plus haute :

  ```bash
  kubectl -n backup create job --from=cronjob/offsite-photos offsite-photos-purge \
    --dry-run=client -o json \
    | jq '.spec.template.spec.containers[0].env += [{"name":"MAX_DELETE","value":"20000"}]' \
    | kubectl apply -f -
  ```

- Erreur réseau vers le stockage : la CiliumNetworkPolicy `offsite` n'autorise
  que `s3.*.backblazeb2.com`.
- `OffsiteBackupStale` : aucune copie réussie depuis 48 h. L'alerte reste
  muette tant que le premier envoi n'est pas terminé.

## Changer de fournisseur

Relancer `scripts/offsite-secret.sh` avec le nouvel endpoint et adapter
`toFQDNs` dans `argocd/base/backup/networkpolicy.yaml`. Chez un fournisseur
sans versions d'objets (R2, par exemple), les 30 jours d'historique
disparaissent.

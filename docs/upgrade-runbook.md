# Upgrade runbook

Ce document décrit la procédure générale. Adapter la version et la fenêtre au
changement réel.

## Règles

- Pas de pré-prod permanent : le test se fait par lecture des release notes,
  backup, fenêtre de maintenance et rollback Git.
- Pour un changement d'infrastructure (Talos, Cilium, Longhorn, CNPG,
  cert-manager, Traefik), sync manuelle ou sync window. État réel et écarts
  dans `docs/change-control.md` : seules `cilium`, `securo` et `traefik` sont
  en manuel aujourd'hui.
- Un upgrade se fait **un nœud à la fois**.
- Ne jamais lancer un upgrade sans snapshot etcd récent.

## Préflight

```bash
make status
make etcd-backup
kubectl --kubeconfig ~/.talos/kubeconfig-prod get nodes
kubectl --kubeconfig ~/.talos/kubeconfig-prod get applications -n argocd
kubectl --kubeconfig ~/.talos/kubeconfig-prod get volumes.longhorn.io -A
kubectl --kubeconfig ~/.talos/kubeconfig-prod get certificates -A
```

Vérifier :

- tous les nœuds `Ready`,
- aucun volume Longhorn `degraded`,
- aucun certificat expiré/proche expiration,
- backups CNPG NetBox/Securo/Immich et Longhorn récents,
- espace disque suffisant,
- release notes lues, breaking changes identifiés.

## Kubernetes

```bash
# dry-run
make k8s-upgrade-check K8S_VERSION=v1.35.x

# upgrade
make k8s-upgrade K8S_VERSION=v1.35.x
```

Le Makefile cible le premier control plane. Surveiller :

```bash
kubectl --kubeconfig ~/.talos/kubeconfig-prod get nodes -w
kubectl --kubeconfig ~/.talos/kubeconfig-prod get pods -A
```

## Talos

### Chemin d'upgrade

Talos ne teste les migrations de configuration qu'entre minors adjacents.
Depuis `v1.12.6`, le chemin est :

- `v1.12.6` → `v1.12.12`
- `v1.12.12` → `v1.13.13`
- `v1.13.13` → `v1.14.7`

État actuel : `v1.13.13`. Prochain palier : `v1.14.7` (images
`metal-installer`).

Ne jamais sauter une minor. Kubernetes reste en `v1.35.3` : Talos 1.13/1.14
supportent Kubernetes 1.35, aucun upgrade Kubernetes n'est nécessaire.

### Images Factory

Les nœuds utilisent des extensions (`qemu-guest-agent`, `i915`,
`iscsi-tools`, `intel-ucode`, `util-linux-tools`). Ne jamais utiliser
`ghcr.io/siderolabs/installer` : l'upgrade perdrait les extensions.

`talconfig.yaml` définit `talosImageURL` par nœud ; talhelper et le Makefile
ajoutent `:<version>`. Le chemin dépend de la version :

- Talos 1.12/1.13 : `factory.talos.dev/installer/<schematic>:<version>`
- Talos 1.14+ : `factory.talos.dev/metal-installer/<schematic>:<version>`

Pour 1.14, mettre à jour les `talosImageURL` dans `talconfig.yaml` avant
`make talos-gen`.

### Préflight

1. Snapshot etcd :

```bash
make etcd-backup
```

2. Snapshot de la VM master sur Proxmox (VM 109) :

```bash
ssh root@192.168.1.11 'qm snapshot 109 pre-talos-<version> --vmstate 0'
```

3. Vérifier les nœuds, les apps, Longhorn, CNPG et les certificats (section
   Préflight ci-dessus).

4. Mettre à jour `talosVersion` dans `talconfig.yaml`, régénérer, puis lancer
   le préflight :

```bash
make talos-gen
make talos-upgrade-check TALOS_VERSION=v1.14.7
```

`talosctl upgrade` n'a pas de dry-run : `talos-upgrade-check` vérifie que
`talconfig.yaml` est aligné et que les images Factory existent dans le
registry.

### Drain et ordre

Un nœud à la fois, master d'abord (VM), puis les workers. Utiliser un client
`talosctl` de la même minor que la version cible :

```bash
make talos-upgrade-check TALOSCTL=/tmp/talosctl-v1.14.7 TALOS_VERSION=v1.14.7
make talos-upgrade TALOSCTL=/tmp/talosctl-v1.14.7 TALOS_VERSION=v1.14.7
```

Le Makefile utilise `TALOS_DRAIN=false` par défaut : le drain reste manuel,
quel que soit le client. C'est le mode recommandé ici : les PDB CNPG et
Longhorn instance-manager peuvent refuser les évictions, et le drain
client-side de `talosctl` 1.13+ échoue alors après 5 minutes en laissant le
nœud cordonné avec la nouvelle image déjà installée.

Drainer manuellement chaque worker avant l'upgrade :

```bash
kubectl --kubeconfig ~/.talos/kubeconfig-prod cordon kube-worker-0X
kubectl --kubeconfig ~/.talos/kubeconfig-prod drain kube-worker-0X \
  --ignore-daemonsets --delete-emptydir-data --force \
  --pod-selector='longhorn.io/component!=instance-manager'
```

Pour laisser `talosctl` 1.13+ drainer les workers automatiquement :

```bash
make talos-upgrade ... TALOS_DRAIN=auto
```

`auto` draine les workers et laisse le control plane non drainé. Vérifier
auparavant que les PDB CNPG/Longhorn autorisent les évictions.

Le Makefile demande confirmation puis met en pause entre chaque nœud.

Avant de drainer un nœud qui héberge un primaire CNPG (`immich-db`,
`securo-db`, `netbox-db`, `crowdsec-db`), déplacer le primaire (switchover ou
suppression du pod après cordon). Vérifier `kubectl get cluster -A` après
chaque opération.

Après chaque nœud, vérifier :

- le nœud est `Ready` et la version Talos attendue ;
- les applications ArgoCD sont `Synced/Healthy` ;
- les clusters CNPG sont `Cluster in healthy state` ;
- Longhorn n'a aucun volume `degraded` avant de passer au suivant (attendre la
  reconstruction des réplicas) ;
- les extensions sont toujours présentes :
  `talosctl -n <IP> get extensions`.

### Rollback

Talos conserve l'image précédente (schéma A/B) : un échec de boot déclenche un
rollback automatique. Rollback manuel :

```bash
talosctl -n <IP> rollback
```

Si le cluster est perdu, restaurer etcd depuis le snapshot et/ou la VM master
depuis Proxmox. Voir `docs/backup-restore.md`.

## Cilium

Cilium n'autorise que les upgrades de minor consécutifs. Ne jamais sauter une
minor.

1. Lire les release notes Cilium.
2. Vérifier `argocd/apps/cilium/kustomization.yaml`.
3. Lancer `make cilium` (Helm) ou laisser ArgoCD synchroniser si le palier est
   prévu.
4. Surveiller les DaemonSets Cilium, Hubble, les nœuds et les IngressRoutes.

## Longhorn

Campagne en cours : 1.7.2 → 1.8.2 → 1.9.2 → 1.10.5 → 1.11.3 → 1.12.2 →
1.13.1. Longhorn n'accepte que la mineure suivante et ne supporte aucun
downgrade : une PR et une sync manuelle par palier. L'app `longhorn` est en
sync manuelle (voir `docs/change-control.md`).

`preUpgradeChecker.jobEnabled` reste à `false` (recommandé par le chart avec
ArgoCD) ; le contrôle de version du manager (`upgradeVersionCheck`) reste
actif et bloque un saut de mineure.

Procédure d'un palier :

1. Avant : `make etcd-backup`, `scripts/backup-configs-local.sh`, backup
   manuel `critical-daily` arrivé dans MinIO, aucun volume `faulted` ou
   `degraded`, aucun BackingImage en échec.
2. Merger la PR du palier, puis sync manuelle de `longhorn` dans ArgoCD.
3. Attendre que les pods `longhorn-manager` soient tous `Running` dans la
   nouvelle version ; aucun `strict decoding error` dans les logs.
4. Upgrade du moteur des volumes : automatique depuis 1.9.2
   (`concurrentAutomaticEngineUpgradePerNodeLimit: 1` dans les values).
   Suivre avec
   `kubectl -n longhorn-system get volumes.longhorn.io -o custom-columns=NAME:.metadata.name,STATE:.status.state,IMAGE:.status.currentImage`,
   puis supprimer l'ancienne engine image quand son REFCOUNT est à 0.
5. Vérifier : volumes `healthy`, PVC `Bound`, apps OK, backup manuel réussi,
   scrape Prometheus, ArgoCD `Synced/Healthy`.
6. Noter le palier dans le journal ci-dessous, attendre 48 h avant le suivant.

Points propres à certains paliers :

- 1.8 : la cible de backup passe de `defaultSettings.backupTarget` à
  `defaultBackupStore` (ConfigMap `longhorn-default-resource`, ressource
  `BackupTarget` `default`). Vérifier qu'elle est `Available`.
- 1.10 : toutes les CRDs Longhorn doivent n'avoir que `v1beta2` dans
  `status.storedVersions` avant le palier (vérifié le 2026-12-21 : OK).
  Piège rencontré : le chart 1.10 retire `spec.conversion` de 5 CRDs
  (`volumes`, `backingimages`, `backuptargets`, `engineimages`, `nodes`).
  En Server-Side Apply, ArgoCD retire `strategy` mais `webhookClientConfig`
  (posé par le manager 1.9) reste : l'API refuse les CRDs
  (`spec.conversion.strategy: Required value`), le schéma reste celui de 1.9
  et les managers 1.10 plantent en `strict decoding error`
  (`spec.backupBlockSize`). Correctif, puis nouvelle sync :
  `for c in volumes backingimages backuptargets engineimages nodes; do kubectl patch crd $c.longhorn.io --type json -p '[{"op":"replace","path":"/spec/conversion","value":{"strategy":"None"}}]'; done`
  Les charts 1.11 et 1.12 n'ont plus de bloc `conversion` : le piège ne
  revient pas. Le Service `longhorn-conversion-webhook`, absent du chart
  depuis 1.10, reste ensuite `OutOfSync` (sync manuelle sans prune) : le
  supprimer avec
  `kubectl -n longhorn-system delete service longhorn-conversion-webhook`.
- 1.12 : viser 1.12.2 (NetworkPolicies internes actives par défaut depuis
  1.12.1, appliquées par Cilium).
- 1.13 : `csi.allowControllerSecretAccess: false`.

| Date | Palier | Résultat |
|---|---|---|
| 2026-12-21 | 1.7.2 → 1.8.2 | OK. BackupTarget `default` migrée et `Available`, 45 volumes en moteur v1.8.2 (upgrade moteur auto activé à la main) |
| 2026-12-21 | 1.8.2 → 1.9.2 | OK. Synchronisé automatiquement au merge (auto-sync encore actif), 45 volumes passés seuls en moteur v1.9.2 |
| 2026-12-22 | 1.9.2 → 1.10.5 | OK après correctif. Sync bloquée par les CRDs (piège `spec.conversion` ci-dessus), débloquée par le patch. Managers 2/2, 45 volumes en moteur v1.10.5, backup manuel `critical-daily` OK, BackupTarget `Available`. Service `longhorn-conversion-webhook` orphelin à supprimer |
| | 1.10.5 → 1.11.3 | PR ouverte |

## CNPG

1. Backup des clusters (`immich-db`, `securo-db`, `netbox-db`). CrowdSec n'a
   pas de backup : ses données sont reconstructibles.
2. Lire les release notes de l'opérateur.
3. Mettre à jour `argocd/apps/cloudnative-pg/kustomization.yaml`.
4. Sync manuelle de l'opérateur.
5. Vérifier les clusters CNPG et les backups.

## Immich 3.4.3 → 4.0.1

Chart `0.14.0` (OCI), image `v4.0.1`. L'app `immich` est en auto-sync :
**merger la PR déclenche la migration**. Les étapes « Avant » se font donc
avant le merge.

Postgres 17.9 et VectorChord 1.1.1 restent en place : la v4 accepte
Postgres ≥ 14 et VectorChord ≥ 0.4 et < 2. Le passage à Postgres 19 est
facultatif et se traiterait à part.

Points à connaître :

- pas de retour arrière du schéma : revenir en v3 impose de restaurer la base ;
- les vecteurs (recherche, visages) sont convertis et réindexés au premier
  démarrage, l'interface est coupée pendant ce temps ;
- les applications mobiles doivent être en v3 ou v4, la v2 n'est plus acceptée ;
- l'URL du machine learning est fixée par le chart et devient non modifiable
  dans l'interface ;
- les liens partagés créés par l'API n'autorisent plus l'envoi par défaut ;
- les en-têtes de sécurité (helmet) sont actifs par défaut : l'intégration
  dans une iframe d'un autre domaine ou un fond de carte externe ne
  fonctionnent plus sans configuration.

### Avant

Ne pas chevaucher un palier Longhorn : volumes `healthy` et aucun upgrade en
cours.

```bash
export KUBECONFIG=~/.talos/kubeconfig-prod

# 1. Backup CNPG vers MinIO, attendre "completed"
kubectl apply -f - <<'EOF'
apiVersion: postgresql.cnpg.io/v1
kind: Backup
metadata:
  name: immich-db-pre-v4
  namespace: immich
spec:
  method: barmanObjectStore
  cluster:
    name: immich-db
EOF
# (nom complet obligatoire : `backup` seul désigne la ressource de Longhorn)
kubectl -n immich get backups.postgresql.cnpg.io immich-db-pre-v4 -w

# 2. Dump local, c'est lui qui sert au retour arrière
DB=$(kubectl -n immich get pod \
  -l cnpg.io/cluster=immich-db,cnpg.io/instanceRole=primary -o name)
kubectl -n immich exec "$DB" -c postgres -- bash -c \
  'set -o pipefail; pg_dump -Fc immich | tee >(sha256sum >&2); s=$?; sleep 1; exit $s' \
  > ~/immich-pre-v4.dump && echo "DUMP OK"
# Les deux empreintes (pod puis Mac) doivent être identiques
shasum -a 256 ~/immich-pre-v4.dump

# 3. Place libre : les tables de vecteurs sont réécrites
kubectl -n immich exec "$DB" -c postgres -- df -h /var/lib/postgresql/data
```

4. Snapshot ZFS des photos, dans le shell TrueNAS. `zfs list` donne le dataset
   monté sur `/mnt/data/photos` (`data/photos` si c'est un dataset à part,
   sinon le parent) :

```bash
zfs list -o name,mountpoint,used | grep /mnt/data
zfs snapshot data/photos@pre-immich-v4
zfs list -t snapshot | grep pre-immich-v4
```

### Pendant et après

```bash
kubectl -n immich get pods -w
kubectl -n immich logs deploy/immich-server -f
```

Ne pas redémarrer le pod tant que les lignes `Reindexing` ne sont pas suivies
de `Reindexed`. La probe de démarrage laisse 30 minutes. Vérifier ensuite :

- la version dans l'interface et l'absence de `schema drift` dans les logs ;
- l'ouverture de photos anciennes, un envoi depuis le téléphone ;
- une recherche par texte et la page des personnes ;
- l'absence d'`OOMKilled` sur `immich-machine-learning`.

Une fois validé, supprimer le snapshot ZFS et le dump local.

### Retour arrière

1. Faire un revert de la PR et la merger, attendre le pod `immich-server` en
   `v3.4.3` (il peut boucler tant que la base est en v4).
2. Restaurer le dump dans une base à côté, puis échanger les noms. La base v4
   reste disponible sous `immich_v4` :

```bash
DB=$(kubectl -n immich get pod \
  -l cnpg.io/cluster=immich-db,cnpg.io/instanceRole=primary -o name)
kubectl -n immich exec "$DB" -c postgres -- \
  psql -c 'CREATE DATABASE immich_restore OWNER immich'
kubectl -n immich exec -i "$DB" -c postgres -- \
  pg_restore -d immich_restore --exit-on-error < ~/immich-pre-v4.dump
kubectl -n immich exec -i "$DB" -c postgres -- psql -v ON_ERROR_STOP=1 <<'EOF'
ALTER DATABASE immich ALLOW_CONNECTIONS false;
SELECT count(pg_terminate_backend(pid)) FROM pg_stat_activity WHERE datname = 'immich';
SELECT pg_sleep(1);
ALTER DATABASE immich RENAME TO immich_v4;
ALTER DATABASE immich_restore RENAME TO immich;
EOF
kubectl -n immich rollout restart deploy/immich-server
```

Les photos envoyées après la migration restent sur le NFS mais ne sont plus
connues de la base restaurée : il faut les réimporter. Ne restaurer le snapshot
ZFS que si des fichiers ont été perdus.

## Traefik 42.4.3 (fait le 2026-11-27)

État actuel : chart `42.4.3`, Traefik `v3.7.20`.

L'upgrade `40.3.0` → `42.4.3` a été effectué le 2026-11-27. Les CRDs 42.4.3
ont été appliquées avant le sync, puis l'app a été synchronisée manuellement.

Prochain palier : `43.0.0` (Traefik 3.8.0), après une période de cooling. Ne
pas sauter directement sans relire les release notes et appliquer les CRDs
correspondantes.

### Pré-requis

- Traefik doit être en **sync manuelle** ou dans une sync window. L'app est
  désormais en sync manuelle via l'exception `traefik` de l'ApplicationSet.
- Exporter les CRDs :

```bash
kubectl --kubeconfig ~/.talos/kubeconfig-prod \
  get crd -o yaml > /tmp/all-crds-backup.yaml
```

### Migration des values

Le chart 42 remplace `logs` par `log` + `accessLog` :

```yaml
log:
  level: INFO
accessLog:
  enabled: true
```

### Upgrade

1. Appliquer les CRDs avant le chart (pour le prochain upgrade, remplacer
   `42.4.3` par `43.0.0`) :

```bash
helm show crds traefik/traefik --version 42.4.3 \
  | kubectl --kubeconfig ~/.talos/kubeconfig-prod \
      apply --server-side --force-conflicts -f -
```

2. Vérifier le rendu :

```bash
kustomize build --enable-helm argocd/apps/traefik >/tmp/traefik.yaml
kubeconform -strict -summary -kubernetes-version 1.35.3 \
  -schema-location default \
  -schema-location 'https://raw.githubusercontent.com/datreeio/CRDs-catalog/main/{{.Group}}/{{.ResourceKind}}_{{.ResourceAPIVersion}}.json' \
  -ignore-missing-schemas /tmp/traefik.yaml
```

3. Mettre Traefik en sync manuelle, puis sync ArgoCD.
4. Vérifier :

```bash
kubectl --kubeconfig ~/.talos/kubeconfig-prod -n traefik get deploy,pods,pdb
kubectl --kubeconfig ~/.talos/kubeconfig-prod get ingressroute -A
kubectl --kubeconfig ~/.talos/kubeconfig-prod get certificates -A
```

- Deployment `traefik` 2/2 ;
- image `traefik:v3.7.20` (ou `v3.8.0` pour le palier 43) ;
- PDB présent ;
- IP LoadBalancer `192.168.1.210` conservée ;
- toutes les IngressRoutes répondent ;
- oauth2-proxy et les apps protégées fonctionnent.

### Rollback

- `git revert` de la version du chart et sync.
- Les CRDs Traefik sont généralement rétrocompatibles, mais conserver
  `/tmp/all-crds-backup.yaml`.
- Si le rollback de chart ne suffit pas, restaurer les CRDs puis resynchroniser.

## ArgoCD (Terraform)

ArgoCD est installé par Terraform (`terraform/resources/argocd`), pas par
ArgoCD lui-même. L'upgrade se fait donc par `terraform apply`, pas par un sync
ArgoCD.

### Préflight

- Lire les notes d'upgrade ArgoCD de chaque minor traversée.
- Vérifier la PR Renovate (chart `argo-cd`) et l'`appVersion`.
- Sauvegarder `terraform.tfstate` et son `.backup`.
- Vérifier que `.config/argocd-oidc-secret` existe.

### Plan

Depuis `terraform/` :

```bash
export TF_VAR_kubeconfig=~/.talos/kubeconfig-prod
export TF_VAR_argocd_oidc_client_id='<client_id>'
export TF_VAR_argocd_oidc_client_secret="$(cat ../.config/argocd-oidc-secret)"
export TF_VAR_argocd_oidc_admin_group='admin'

terraform plan -out=tfplan-argocd
```

Les variables OIDC sont **obligatoires** : sans elles, le plan supprime la
config OIDC. Le plan attendu est `0 to add, 1 to change, 0 to destroy` (seul le
release Helm). Si autre chose bouge, arrêter.

### Apply

```bash
terraform apply tfplan-argocd
```

### Vérifier

```bash
helm -n argocd list
kubectl --kubeconfig ~/.talos/kubeconfig-prod -n argocd get pods
kubectl --kubeconfig ~/.talos/kubeconfig-prod -n argocd \
  get cm argocd-cm -o jsonpath='{.data.oidc\.config}'
curl -s https://argocd.streamixs.com/api/v1/settings | jq .oidcConfig
```

- Redirection `argocd.streamixs.com/auth/login` vers Pocket-ID.
- Sync d'une app KSOPS (`monitoring`) pour valider le repo-server.
- Applications `Synced` / `Healthy`.

### Rollback

- Revenir à la version précédente du chart dans Terraform, puis plan/apply avec
  les variables OIDC.
- Les CRDs ArgoCD sont normalement rétrocompatibles ; conserver une sauvegarde
  des CRDs avant un saut majeur.
- Le state est sauvegardé avant l'apply.

## Traefik / cert-manager

- Lire les breaking changes.
- Sync manuelle.
- Vérifier les certificats et les IngressRoutes.

## Rollback

- GitOps : `git revert` du commit fautif, puis sync ArgoCD.
- Talos/Kubernetes : utiliser les snapshots etcd et la procédure Talos.
- CNPG/Longhorn : restore depuis backup.
- Documenter l'incident et la décision.

## Post-upgrade

- `make status`
- Applications ArgoCD `Synced` / `Healthy`
- Certificats `Ready`
- Volumes Longhorn `healthy`
- Aucun pod en `CrashLoopBackOff`
- Backup suivant planifié

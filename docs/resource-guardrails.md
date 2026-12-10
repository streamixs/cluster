# Garde-fous de ressources

Cette page decrit le dimensionnement des workloads : Phase 1 (requests et
limites pour chaque conteneur), puis Phase 2 (recalibrage des workloads
bursty). Les valeurs ci-dessous sont celles appliquees au 2026-12-10 ; elles
restent a surveiller avec Goldilocks et `kubectl top`.

## Objectif

Aucun conteneur ne doit etre `BestEffort`. Un conteneur sans request ni limite
peut consommer toute la memoire d'un noeud avant que le kubelet ne reagisse.
Les workloads critiques (Cilium, CoreDNS, Traefik, cert-manager, CNPG,
Longhorn, ArgoCD, monitoring) ont en plus des valeurs explicites et des
limites connues.

## Trois niveaux

1. **Ressources explicites** dans les manifests, les values Helm ou les values
   Terraform. C'est la source de verite pour les workloads nommes.
2. **LimitRange** par namespace. Il s'applique a l'admission des nouveaux pods
   et couvre les sidecars, les init containers et les pods crees
   dynamiquement par un operateur.
3. **Workloads dynamiques** (Longhorn, Trivy, backups CNPG) : ils heritent du
   LimitRange du namespace. Leurs ressources ne sont pas dans Git parce que
   le chart 1.7.2 de Longhorn ne les expose pas et que l'operateur Trivy ne
   permet pas de les fixer par values.

## LimitRange

| Namespace(s) | `defaultRequest` | `default` (limites) | `max` |
|---|---|---|---|
| generique (auth, backup, cnpg-system, crowdsec, goldilocks, hermes, immich, metrics-server, monitoring, netbox, securo, traefik, trivy-system, argo-rollouts, kube-system) | 20m / 64Mi | 500m / 512Mi | 16 CPU / 16Gi |
| argocd | 100m / 256Mi | 1 CPU / 2Gi | 8 CPU / 8Gi |
| media | 20m / 64Mi | 2 CPU / 512Mi | 8 CPU / 8Gi |
| longhorn-system | 20m / 64Mi | 2 CPU / 3Gi | 4 CPU / 8Gi |

Le LimitRange generique est dans `argocd/base/limitrange/`. Les cas
particuliers sont dans `argocd/apps/argocd/limitrange.yaml`,
`argocd/apps/media/limitrange.yaml` et
`argocd/apps/longhorn/limitrange.yaml`.

### Pourquoi ces exceptions

- **argocd** : l'installation est pilotee par Terraform. Le LimitRange peut
  etre synchronise avant `terraform apply`, et l'application-controller
  consomme ~585Mi sans ressources dans son StatefulSet. Un plafond generique
  de 512Mi le ferait OOM au premier redemarrage; le plafond local est donc de
  2Gi, au-dessus des 1,5Gi des values Terraform.
- **media** : qBittorrent et Plex sont bursty. Plex a maintenant
  `500m / 1Gi` en request et `4 CPU / 2Gi` en limite (GPU i915, transcodage
  materiel confirme) ; qBittorrent et le seed ont `250-300m / 1Gi` en request
  et `2 CPU / 6Gi` en limite.
- **longhorn-system** : `instance-manager` consomme environ 1,2Gi et peut
  monter pendant un rebuild de replica. Un defaut a 512Mi declencherait des
  OOM. La limite de 3Gi couvre le pic; les requetes restent basses pour ne pas
  bloquer le scheduler avec les pods CSI, qui sont nombreux et minuscules.

## Workloads couverts par des valeurs explicites

| Composant | Requests | Limites |
|---|---|---|
| Cilium agent | 250m / 256Mi | 1 CPU / 512Mi |
| Cilium init containers | 10m / 32Mi | 200m / 128Mi |
| Cilium install-cni-binaries | 100m / 16Mi | 1 CPU / 1Gi |
| Cilium operator | 50m / 128Mi | 200m / 256Mi |
| Cilium Envoy | 20m / 32Mi | 200m / 128Mi |
| Hubble relay | 20m / 64Mi | 200m / 256Mi |
| Hubble UI backend/frontend | 10m / 32Mi | 100m / 128Mi |
| cert-manager, cainjector, webhook, startupapicheck | 10m / 32Mi | 100m / 128Mi |
| Traefik (x3) | 50m / 128Mi | 1 CPU / 512Mi |
| Longhorn manager | 50m / 384Mi | 200m / 512Mi |
| Longhorn driver-deployer et UI | 10m / 32Mi | 100m / 128Mi |
| Longhorn jobs post-upgrade/uninstall | 10m / 32Mi | 100m / 128Mi |
| ArgoCD controller | 100m / 1Gi | 500m / 1,5Gi |
| ArgoCD server | 20m / 128Mi | 200m / 256Mi |
| ArgoCD repo-server | 50m / 256Mi | 1 CPU / 1Gi |
| ArgoCD repo-server init KSOPS | 10m / 32Mi | 100m / 128Mi |
| ArgoCD redis | 25m / 100Mi | 200m / 128Mi |
| ArgoCD dex, notifications, applicationSet | 10m / 32Mi | 100m / 128Mi |
| NetBox web | 50m / 512Mi | 500m / 2Gi |
| NetBox worker | 50m / 384Mi | 500m / 768Mi |
| NetBox valkey | 50m / 100Mi | 200m / 128Mi |
| NetBox sync | 100m / 128Mi | 500m / 512Mi |
| Immich server | 100m / 1,5Gi | 1 CPU / 2,5Gi |
| Immich machine-learning | 100m / 256Mi | 1 CPU / 512Mi |
| Immich valkey | 50m / 64Mi | 200m / 128Mi |
| Securo redis | 50m / 64Mi | 200m / 128Mi |
| Grafana | 50m / 384Mi | 500m / 512Mi |
| Grafana sidecars | 10m / 64Mi | 200m / 128Mi |
| Prometheus | 300m / 1,5Gi | 2 CPU / 4Gi |
| Promtail | 50m / 128Mi | 200m / 256Mi |
| Goldilocks controller | 25m / 128Mi | 500m / 256Mi |
| kube-state-metrics | 20m / 64Mi | 100m / 128Mi |
| node-exporter | 20m / 32Mi | 500m / 128Mi |
| Prometheus operator | 25m / 64Mi | 500m / 256Mi |
| Prometheus/Alertmanager config-reloader | 10m / 32Mi | 200m / 128Mi |
| Loki rules sidecar | 10m / 64Mi | 50m / 128Mi |
| Argo Rollouts | 10m / 32Mi | 100m / 128Mi |
| etcd-snapshot cleanup | 10m / 32Mi | 100m / 128Mi |
| etcd-snapshot talos-backup | 100m / 128Mi | 500m / 512Mi |
| CrowdSec agent | 50m / 128Mi | 500m / 256Mi |
| CrowdSec LAPI | 100m / 256Mi | 500m / 512Mi |
| CrowdSec Web UI | 100m / 256Mi | 500m / 1Gi |
| CrowdSec wait-for-db / wait-for-lapi | 10m / 16Mi - 5m / 16Mi | 100m / 64Mi - 100m / 50Mi |
| CrowdSec web UI bootstrap | 50m / 64Mi | 200m / 128Mi |
| Jellyseerr fix-permissions | 10m / 16Mi | 50m / 64Mi |
| Hermes | 50m / 1,5Gi | 2 CPU / 2Gi |
| Plex | 500m / 1Gi | 4 CPU / 2Gi + i915 |
| qBittorrent | 250m / 1Gi | 2 CPU / 6Gi |
| qBittorrent-seed | 300m / 1Gi | 2 CPU / 6Gi |
| Sonarr | 50m / 384Mi | 500m / 768Mi |
| Radarr / Lidarr | 50m / 512Mi | 500m / 768Mi |
| Prowlarr | 50m / 256Mi | 500m / 512Mi |
| Jellyseerr / Mixarr | 50m / 384Mi | 500m / 768Mi |
| Tautulli | 20m / 256Mi | 200m / 512Mi |
| Autobrr | 20m / 128Mi | 200m / 256Mi |
| Qui | 20m / 256Mi | 200m / 512Mi |

## Cas particuliers

- **Plex** : `500m / 1Gi` en request, `4 CPU / 2Gi` en limite, GPU i915.
  Le transcodage materiel est confirme dans Plex (H264 HW -> HEVC HW).
- **qBittorrent et qBittorrent-seed** : `250-300m / 1Gi` en request,
  `2 CPU / 6Gi` en limite. Les rechecks restent possibles sans throttling.
- **CoreDNS** : deployment gere par Talos, pas par ce depot. Le LimitRange de
  `kube-system` lui ajoutera une limite CPU de 500m au prochain redemarrage.
- **ArgoCD** : l'installation est pilotee par Terraform
  (`terraform/resources/argocd/argocd-values.yaml`). Les ressources ne
  s'appliquent qu'apres `terraform apply`, pas au sync ArgoCD.

## Verification

```bash
# LimitRanges presents
kubectl --kubeconfig ~/.talos/kubeconfig-prod get limitrange -A

# Conteneurs sans request ou sans limite (hors pods dynamiques qui prennent
# le LimitRange a leur prochain demarrage)
kubectl --kubeconfig ~/.talos/kubeconfig-prod get pods -A -o json \
  | jq -r '.items[] | .metadata.namespace as $ns | .metadata.name as $pod
      | .spec.containers[] | select((.resources.requests.cpu // "") == ""
      or (.resources.limits.memory // "") == "")
      | "\($ns)/\($pod)/\(.name)"'

# OOM et evictions
kubectl --kubeconfig ~/.talos/kubeconfig-prod get events -A \
  --field-selector reason=OOMKilling
kubectl --kubeconfig ~/.talos/kubeconfig-prod get events -A \
  --field-selector reason=Evicted

# Consommation apres 24-48 h
kubectl --kubeconfig ~/.talos/kubeconfig-prod top pods -A
```

## Ordre de deploiement conseille

1. LimitRanges et workloads sans redemarrage (Argo Rollouts, backup,
   CrowdSec init, Jellyseerr init, Securo Redis, Immich).
2. cert-manager, metrics-server, Goldilocks, monitoring.
3. Traefik (3 replicas, PDB `maxUnavailable: 1`).
4. Cilium, un noeud a la fois (`maxUnavailable: 1`).
5. Longhorn (manager, driver, UI), puis surveiller les rebuilds.
6. `terraform apply` pour ArgoCD.
7. Media (Plex, qBittorrent et *arr) : surveiller les rechecks qBittorrent et
   les flux Plex apres le rollout.

Les LimitRanges ne modifient pas les pods deja crees. Les pods dynamiques de
Longhorn gardent leurs ressources actuelles jusqu'a leur prochain
redemarrage; le LimitRange les couvre a ce moment-la.

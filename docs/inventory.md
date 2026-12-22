# Inventaire

> Document opérationnel. Ne jamais y mettre de secret. Mettre à jour après
> chaque changement d'infra.

## Nœuds

| Rôle | Hostname | IP | Disque |
|---|---|---|---|
| Control plane | `kube-master-01` | `192.168.1.30` | `/dev/sda` |
| Worker | `kube-worker-01` | `192.168.1.40` | `/dev/nvme0n1` |
| Worker | `kube-worker-02` | `192.168.1.41` | `/dev/nvme0n1` |
| Worker | `kube-worker-03` | `192.168.1.42` | `/dev/nvme0n1` |

- Talos : `v1.13.13`
- Kubernetes : `v1.35.3`
- Traefik : chart `42.4.3`, image `v3.7.20`, 3 réplicas
- ArgoCD : chart `9.7.1`, image `v3.4.4`
- Applications ArgoCD : 21, dont 18 en auto-sync et 3 en manuel
  (`cilium`, `securo`, `traefik`)
- Endpoint API : `https://192.168.1.30:6443`
- Control plane unique : pas de HA. Décision DR/RTO suivie dans `TODO.md`.

## Réseau / LoadBalancer

| Usage | IP |
|---|---|
| Traefik | `192.168.1.210` |
| qBittorrent BitTorrent | `192.168.1.219` |
| qBittorrent seed BitTorrent | `192.168.1.220` |
| Pool Cilium LB | `192.168.1.210`–`192.168.1.220` |

## Stockage

| Usage | Type | Emplacement |
|---|---|---|
| Médias | NFS | `192.168.1.10:/mnt/data/media` (9 Ti, RWX) |
| Photos Immich | NFS | `192.168.1.10:/mnt/data/photos` (2 Ti, RWX) |
| Configs apps | Longhorn | PVC RWO, 2 réplicas |
| DB Immich / Securo / NetBox / CrowdSec | Longhorn via CNPG | PVC RWO |
| Backups critiques | MinIO (silo) | `192.168.1.7:9000`, bucket `streamixs-backups`, 48 Go extensible |

## Services externes

| Service | IP | Port |
|---|---|---|
| TrueNAS | `192.168.1.10` | 80 |
| Silo MinIO (backups) | `192.168.1.7` | 9000 API, 9001 UI |
| Pocket-ID | `192.168.1.4` | 1411 |
| Home Assistant | `192.168.1.21` | 8123 |
| Ollama (VM Proxmox) | `192.168.1.22` | 11434 |

## Domaines / Ingress

| Host | App | Auth |
|---|---|---|
| `argocd.streamixs.com` | ArgoCD | OIDC Pocket-ID + RBAC groupe `admin` (admin local en secours) |
| `crowdsec.streamixs.com` | CrowdSec Web UI | forward-auth + admin local |
| `goldilocks.streamixs.com` | Goldilocks (VPA) | forward-auth |
| `auth.streamixs.com` | Pocket-ID | native |
| `oauth.streamixs.com` | oauth2-proxy callback (`/oauth2/`) | native |
| `grafana.streamixs.com` | Grafana | forward-auth |
| `prometheus.streamixs.com` | Prometheus | forward-auth |
| `alertmanager.streamixs.com` | Alertmanager | forward-auth |
| `photos.streamixs.com` | Immich | native |
| `securo.streamixs.com` | Securo | OIDC natif |
| `hermes.streamixs.com` | Hermes | OIDC natif |
| `plex.streamixs.com` | Plex | native Plex |
| `ha.streamixs.com` | Home Assistant | native |
| `truenas.streamixs.com` | TrueNAS | forward-auth |
| `sonarr.streamixs.com` | Sonarr | forward-auth |
| `radarr.streamixs.com` | Radarr | forward-auth |
| `lidarr.streamixs.com` | Lidarr | forward-auth |
| `prowlarr.streamixs.com` | Prowlarr | forward-auth |
| `qbittorrent.streamixs.com` | qBittorrent | forward-auth |
| `qbittorrent-seed.streamixs.com` | qBittorrent seed | forward-auth |
| `jellyseerr` / `seerr.streamixs.com` | Jellyseerr | forward-auth |
| `autobrr.streamixs.com` | Autobrr | forward-auth |
| `qui.streamixs.com` | Qui | forward-auth |
| `tautulli.streamixs.com` | Tautulli | forward-auth |
| `mixarr.streamixs.com` | Mixarr | forward-auth |
| `cmdarr.streamixs.com` | Cmdarr | forward-auth |
| `netbox.streamixs.com` | NetBox (CMDB/IPAM) | OIDC natif Pocket-ID |

## Ports notables

- Traefik : 80/443, metrics 9100.
- qBittorrent BT : 30881 TCP/UDP -> `192.168.1.219` (le routeur doit
  forwarder TCP **et** UDP ; UDP est necessaire a DHT/uTP).
- qBittorrent seed BT : 30882 TCP/UDP -> `192.168.1.220` (meme remarque).
- Plex : 32400 TCP (NodePort, bypass Traefik). DLNA desactive, pas de port UDP
  GDM necessaire.
- ArgoCD server : 80/443 (HTTP interne, `server.insecure: true`).
- oauth2-proxy : 4180 (auth), 44180 (metrics).
- metrics-server : 443 (API `metrics.k8s.io`), 10250 (scrape kubelet).

Plex, qBittorrent et qBittorrent-seed ont une anti-affinite `required` par
hostname : ils occupent chacun un worker distinct. Avec 3 workers, la perte
d'un noeud laisse le pod deplace en `Pending` jusqu'au retour du noeud.

## Secrets

| Secret | Emplacement |
|---|---|
| Clé age | `.config/age.agekey` (gitignored, copie hors ligne faite) |
| Credentials MinIO backups | `.config/minio-backup.env` (gitignored) + Secrets SOPS |
| Copie hors site (S3 + chiffrement) | `argocd/base/backup/secrets/offsite-credentials.yaml` |
| Secrets SOPS | fichiers `*.sops.yaml` et `*/secrets/*.yaml` |
| State Terraform | `terraform/terraform.tfstate` (local, contient des secrets) |
| Client secret OIDC ArgoCD | `.config/argocd-oidc-secret` (gitignored) + state Terraform |
| Secrets Talos | `talos/prod/talsecret.sops.yaml` (chiffré) |

## Vérifications

```bash
make status
kubectl --kubeconfig ~/.talos/kubeconfig-prod get applications -n argocd
kubectl --kubeconfig ~/.talos/kubeconfig-prod get certificates -A
kubectl --kubeconfig ~/.talos/kubeconfig-prod get volumes.longhorn.io -A
```

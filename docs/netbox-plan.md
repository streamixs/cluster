# NetBox — plan de déploiement et d'intégration

> Statut : socle déployé en décembre 2026. OIDC Pocket-ID, CNPG avec backup et
> sync Kubernetes sont en place. Les phases d'intégration (import
> Proxmox/TrueNAS, check IPAM, runbook) restent ouvertes.
> Périmètre retenu : DCIM complet + IPAM + catalogue de services + sync Kubernetes.

## État au 2026-12-10

- Application `argocd/apps/netbox` déployée avec le chart `8.4.3`, image
  `v4.7.6` et OIDC Pocket-ID.
- `netbox-db` : CNPG 1 instance, backup quotidien vers MinIO (14 j). Restore
  non testé à ce jour.
- `netbox-sync` : CronJob toutes les 15 min, token API dédié.
- Reste à faire : import Proxmox/TrueNAS, check IPAM, `docs/netbox.md`,
  plugin Kea et validation du restore.

## Objectif

Faire de NetBox la **CMDB/IPAM du lab**, pas un wiki de plus :

- réserver et valider les adresses IP (pool Cilium, nœuds, services externes) ;
- cataloguer les services : URL, VIP, ports, namespace, auth, backup ;
- documenter le chemin réseau : box → VIP Cilium → Service → pod ;
- exposer une API pour automatiser l'inventaire et les contrôles.

Git reste la source de vérité des manifests Kubernetes. NetBox ne remplace
ni GitOps, ni SOPS, ni les secrets.

## Décisions retenues

1. **Périmètre** : DCIM complet (matériel, câblage, racks, garanties), plus
   IPAM et catalogue de services.
2. **Authentification** : OIDC natif Pocket-ID, admin local en secours.
3. **Import** : Proxmox et TrueNAS dès la phase 2 ; bootstrap YAML pour les
   devices sans API (routeur, switch, AP, onduleur).
4. **Contrôle IPAM** : API NetBox publique avec token read-only pour GitHub
   Actions, en plus du check in-cluster/local.
5. **Plugins** : `netbox-kea-ng` pour Kea (image custom + build CI) ;
   pas de plugin pour Proxmox/TrueNAS/SNMP, sync custom.

## Architecture cible

Namespace : `netbox`.

```text
Internet / LAN
   │
   ▼
Traefik (netbox.streamixs.com, TLS wildcard, CrowdSec)
   │
   ├── NetBox web (chart netbox 8.4.3, image v4.7.6)
   ├── NetBox worker + housekeeping
   ├── PostgreSQL CNPG (1 instance, 5 Gi Longhorn, backup MinIO)
   ├── Valkey/Redis (Deployment, emptyDir, cache + queue)
   └── PVC media/reports (Longhorn 5 Gi, non critique)
```

### Composants

| Composant | Choix | Remarque |
|---|---|---|
| Chart | `netboxlabs/netbox` `8.4.3` | app `v4.7.6` |
| Image | `ghcr.io/netbox-community/netbox:v4.7.6` | épinglée, suivie par Renovate |
| PostgreSQL | CNPG, 1 instance, 5 Gi | backup quotidien vers MinIO |
| Valkey | `valkey/valkey:8-alpine` ou sous-chart | cache/queue, perte acceptable |
| Stockage | Longhorn 5 Gi | media/reports, pas critique |
| Auth | OIDC Pocket-ID | fallback `forward-auth` |
| Ingress | Traefik + cert-manager | `netbox.streamixs.com` |
| Secrets | SOPS/KSOPS | secret key, DB, Valkey, OIDC, tokens |
| Backup | CNPG `ScheduledBackup` | rétention 14 j, restore à tester |

### Compatibilité

| Élément | Version / contrainte | Statut |
|---|---|---|
| Kubernetes | 1.35.3 | compatible |
| Helm | 3.16.4 | chart 8.4.3 |
| Kustomize | 5.8.3 | rendu Helm |
| ArgoCD | 3.4.4 + KSOPS | compatible |
| PostgreSQL | 17 (CNPG) | NetBox v4.7.6 exige ≥ 14 |
| Valkey/Redis | 8 / 7 | cache et queue |
| Longhorn | RWO | PVC media + DB |
| Cilium | 1.20.x | NetworkPolicy |
| Traefik | 3.7.x | IngressRoute |
| cert-manager | wildcard `*.streamixs.com` | TLS |
| Pocket-ID | OIDC discovery | callback `/oauth/complete/oidc/` |
| Renovate | chart/image | merge manuel |
| Python | image NetBox | aucune dépendance hôte |

### Intégrations externes

| Système | Intégration | Compatibilité / limite |
|---|---|---|
| **Proxmox VE** | API token, sync VMs/nœuds | optionnel, lecture seule ; version API à figer |
| **Kea DHCP** | plugin `netbox-kea-ng`, Control Agent + `lease_cmds` | baux + sync IPAM ; image NetBox custom |
| **TrueNAS** | API key, import pools/datasets | NetBox ne modélise pas NFS nativement ; import initial + champs custom |
| **Routeur** | pas d'API fiable | port forwards saisis manuellement dans NetBox (Service + champs custom) |
| **Cloudflare** | API token / plugin DNS | optionnel ; le wildcard DNS rend le gain faible |
| **Pocket-ID** | OIDC | callback et groupe `admin` à créer |
| **cert-manager** | API K8s | sync des Certificate |
| **Prometheus/Grafana** | ServiceMonitor | métriques NetBox + alertes |
| **ArgoCD** | Application `netbox` | pas de dépendance critique |
| **Cilium** | annotations `lbipam.cilium.io/ips` | contrôle IPAM |
| **GitHub Actions** | **ne peut pas joindre le LAN** | contrôle IPAM in-cluster ou local, pas en CI hébergée |

## Modèle de données

### IPAM

- Préfixe `192.168.1.0/24`, VLAN `LAN`.
- Plages :
  - nœuds `.30`, `.40`, `.41`, `.42` ;
  - pool Cilium `.210`–`.220` ;
  - services externes `.4`, `.7`, `.10`, `.21`, `.22` ;
  - DHCP/routeur, WireGuard, réservations.
- Chaque VIP Cilium : `IPAddress` rôle `VIP`, description, DNS name,
  propriétaire, tag `cilium-lb`.

### DCIM

- Site `home`, rack `rack-1`.
- Devices : box, switch, Proxmox, TrueNAS, 4 mini-PC, AP, onduleur.
- Interfaces, IPs, MAC, numéros de série, garanties.
- VMs Proxmox : Pocket-ID, Home Assistant, Ollama, MinIO.
- Cluster Kubernetes `streamixs-prod` et devices des nœuds.

### Services / ingress

- Service NetBox par application : nom, ports, protocole, IP, URL.
- Champs custom :
  - `k8s_namespace`, `k8s_service`, `argocd_app` ;
  - `external_url`, `auth`, `backup_policy` ;
  - `managed_by` (`netbox-sync`, `manual`).
- Tags : `prod`, `media`, `monitoring`, `external`, `critical`.
- Port forwards : `Service` sur le device routeur + champs
  `external_port`, `internal_ip`, `internal_port`, `protocol`.

## Phases

### Phase 0 — validation (0,5 j)

- Valider les 5 décisions ci-dessus.
- Figer chart/image NetBox, version PostgreSQL/Valkey.
- Valider OIDC Pocket-ID ou choisir `forward-auth`.
- Décider si l'API `/api/` doit être accessible aux runners CI.

### Phase 1 — socle NetBox (1–2 j)

- `argocd/apps/netbox/` : kustomization, values, namespace.
- CNPG `netbox-db` (1 instance, 5 Gi, backup MinIO).
- Valkey/Redis (Deployment + Service + emptyDir).
- Chart NetBox : DB externe, Valkey externe, PVC 5 Gi Longhorn.
- Secrets SOPS : `secret_key`, DB, Valkey, superuser, OIDC.
- IngressRoute `netbox.streamixs.com`, CrowdSec, TLS wildcard.
- OIDC Pocket-ID + admin local de secours.
- NetworkPolicy : ingress Traefik ; egress DNS, DB, Valkey, Pocket-ID, API K8s.
- `ScheduledBackup` CNPG + alerte backup.

**Critères** : UI et API NetBox up, login OIDC OK, admin local OK,
backup CNPG visible, restore à valider.

### Phase 2 — inventaire initial (2–3 j)

- Fichier `inventory/netbox.yaml` versionné pour les devices sans API.
- Job `netbox-bootstrap` idempotent (PostSync ou exécution manuelle) :
  - préfixe, VLAN, plages, nœuds, devices, VMs ;
  - services existants, domaines, port forwards.
- Import Proxmox (API token read-only) : nœuds, VMs, stockage.
- Import TrueNAS (API key read-only) : pools, datasets, partages NFS.
  L'API REST `/api/v2.0` n'applique pas les rôles RBAC (403 avec
  `READONLY_ADMIN`) ; le sync utilise l'API JSON-RPC WebSocket
  `/api/current`, où le rôle read-only est respecté.
- Ne jamais écraser un objet `managed_by=manual`.

**Critères** : `docs/inventory.md` et NetBox racontent la même histoire ;
le tableau des port forwards est dans NetBox.

### Phase 3 — sync Kubernetes (2–3 j)

- `netbox-sync` CronJob (toutes les 15 min) :
  - ServiceAccount read-only : Services, IngressRoutes, Namespaces,
    Certificates ;
  - token NetBox write, stocké SOPS ;
  - upsert des IPAM/Services, tags `managed_by=netbox-sync` ;
  - mode `--dry-run` et logs structurés ;
  - ne supprime que les objets qu'il a créés.
- Contrôle IPAM :
  - `netbox-sync --check` in-cluster et `make netbox-check` local ;
  - refus des doublons, IP hors plage, annotation non réservée ;
  - API NetBox publique `/api/` avec token read-only, utilisée par GitHub
    Actions (secret `NETBOX_API_TOKEN`) ; l'UI reste derrière OIDC.

**Critères** : deux exécutions consécutives ne changent rien ; une VIP
dupliquée est détectée ; le sync ne touche pas aux objets manuels.

### Phase 4 — intégrations externes complémentaires (optionnel)

- Cloudflare : optionnel, plugin DNS ou script.
- Routeur/switch/AP/onduleur : saisie manuelle ou SNMP si disponible.
- Proxmox/TrueNAS : déjà importés en phase 2, compléter les champs DCIM.

### Phase 5 — exploitation (0,5 j)

- `docs/netbox.md` : runbook, ajout d'une VIP, restore, upgrade.
- Dashboard Grafana + alertes (NetBox down, DB, backup).
- Upgrade NetBox : backup DB avant migration, fenêtre manuelle.

## Sécurité

- OIDC Pocket-ID natif ; admin local en break-glass.
- Si `forward-auth` : exclure `/api/` du middleware pour les tokens, ou
  utiliser un IngressRoute dédié.
- Tokens NetBox :
  - write pour `netbox-sync` ;
  - read-only pour le contrôle local/CI ;
  - rotation documentée.
- Pas de secrets dans NetBox (SOPS uniquement).
- NetworkPolicy stricte ; CrowdSec sur l'IngressRoute.
- API publique : à éviter ; si nécessaire, token read-only + rate limit.

## Backup / restore

- PostgreSQL : `ScheduledBackup` CNPG quotidien vers MinIO,
  rétention 14 j.
- PVC media/reports : non critique, reconstructible.
- Test de restore NetBox dans un namespace jetable avant mise en prod.
- La perte de NetBox ne doit pas bloquer les workloads : l'inventaire est
  une aide, pas une dépendance runtime.

## Risques

- **Chart Bitnami** : sous-charts PostgreSQL/Valkey ; on les désactive mais
  il faut valider le rendu et les futures mises à jour.
- **OIDC NetBox** : configuration python-social-auth plus délicate que
  `forward-auth` ; fallback prévu.
- **Drift** : NetBox peut diverger de Git ; le sync doit être idempotent et
  ne pas écraser le manuel.
- **API publique** : exposition volontaire de l'inventaire en lecture ;
  token read-only, rate limit/CrowdSec, rotation.
- **Routeur sans API** : port forwards manuels, donc documentaires.
- **Ressources** : ~1–2 Gi RAM, 1–2 CPU ; à surveiller avec Goldilocks.

## Estimation

| Phase | Effort |
|---|---|
| 0 — validation | 0,5 j |
| 1 — socle | 1–2 j |
| 2 — inventaire | 1 j |
| 3 — sync + check | 2–3 j |
| 4 — intégrations | 1–2 j par source |
| 5 — docs/ops | 0,5 j |

## Critères d'acceptation

- `https://netbox.streamixs.com` avec OIDC Pocket-ID + admin local.
- API NetBox accessible avec token depuis le cluster.
- Backup CNPG quotidien + restore testé.
- `netbox-sync` idempotent, dry-run, tags `managed_by`.
- Pool Cilium, nœuds, services et port forwards présents.
- Une VIP dupliquée est détectée par le check IPAM.
- `docs/netbox.md` et `docs/inventory.md` cohérents.

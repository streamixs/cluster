# TODO

> Revue 2026-12-10 — état vérifié sur le cluster prod (Talos v1.13.13,
> Kubernetes v1.35.3, 21 Applications ArgoCD).
> Un seul environnement permanent : `prod`. Le lab de test est jetable
> (`kind`/`k3d`) et n'est jamais synchronisé avec la prod.
> Complété le même jour par une revue statique du dépôt (cluster injoignable
> pendant la revue) : préservation des ressources ArgoCD, tags flottants,
> fail-closed CrowdSec, NetworkPolicy Longhorn, timeouts Traefik, restore
> Hermes, Renovate.

## P0 — Données et reprise

- [ ] **Restore complet depuis la copie hors site** : seule une relecture par
      échantillon est faite (2026-12-28). Remonter une base CNPG et un volume
      Longhorn dans le lab jetable à partir de `vault:minio`.
- [ ] **Snapshots TrueNAS** : ZFS + réplication pour `/mnt/data/photos` et
      `/mnt/data/media` (~11 To). Ce n'est pas couvert par le silo de 48 Go.
- [ ] **Policy MinIO** : restreindre la clé au seul bucket
      `streamixs-backups` (aujourd'hui policy large `readwrite`).
- [ ] **Restore etcd sur cluster jetable** : le snapshot est testé
      (déchiffrement + `zstd -t`), pas le restore complet. Mesurer le RTO réel
      et le documenter.
- [ ] **Décision control plane** : 1 CP + restore ou 3 CP. Écrire le choix,
      le RTO/RPO et le drill associé.
- [ ] **Backup NetBox** : le backup quotidien existe (02:45, 14 j), mais le
      restore n'est pas testé. Faire un restore dans un namespace scratch.
- [ ] **Restore Hermes (`scripts/hermes-backup.sh`, pas encore commité)** :
      la procédure extrait `state.db` sans supprimer `state.db-wal` et
      `state.db-shm` restés sur le volume. SQLite rejouerait alors un WAL
      périmé sur la base restaurée. Ajouter un `rm -f` de ces deux fichiers
      avant l'extraction, et chiffrer l'archive avec age (elle contient
      `auth.json` en clair).

## P0/P1 — Change control et upgrades

- [ ] **Aligner l'auto-sync** : 18 applications sur 21 sont en
      `prune + selfHeal`. Seules `cilium`, `securo` et `traefik` sont en
      manuel. `longhorn`, `cloudnative-pg`, `cert-manager`, `immich` et
      `monitoring` s'upgradent donc au merge. Passer les composants à risque
      en manuel/sync window, ou acter l'inverse dans `docs/change-control.md`.
- [ ] **Sync waves** : CNPG → Immich/Securo/NetBox/CrowdSec,
      cert-manager → Traefik, monitoring → ServiceMonitors.
- [ ] **`Prune=false`** sur les CRDs, PVC/PV et clusters CNPG.
- [ ] **Notifications ArgoCD** : aucun service ni trigger configuré
      aujourd'hui.
- [ ] **Longhorn 1.7.2** : six mineures de retard. Campagne 1.8.2 → 1.9.2 →
      1.10.5 → 1.11.3 → 1.12.2 → 1.13.1, un palier à la fois en sync
      manuelle, avec snapshot etcd, backup Longhorn et copie locale des
      configs media (`scripts/backup-configs-local.sh`). Garder
      `preUpgradeChecker.jobEnabled: false` (recommandé par le chart avec
      ArgoCD), le contrôle `upgradeVersionCheck` du manager reste actif.
- [ ] **Bootstrap rejouable** : Talos, Cilium et ArgoCD sont posés par
      `make`/Terraform. Le state Terraform local contient la clé age et le
      mot de passe admin en clair. Tester un bootstrap à blanc sur lab et
      documenter la reprise.

## P1 — Surface d'attaque

- [ ] **PSS** : namespaces applicatifs encore sans `enforce` : `securo`,
      `traefik`, `cnpg-system`, `argo-rollouts`. `kube-system` est géré par
      Talos et reste hors périmètre.
- [ ] **NetworkPolicies** : en priorité `longhorn-system` (API Longhorn
      `:9500` et UI sans authentification, joignables depuis n'importe quel
      pod : un pod compromis peut supprimer volumes et backups), puis `media`
      (qBittorrent exposé au réseau BitTorrent, conteneurs root). Ensuite
      `immich`, `monitoring`, `goldilocks`, `trivy-system`, `argo-rollouts`.
      Aujourd'hui couverts : `argocd`, `auth`, `backup`, `crowdsec`,
      `hermes`, `netbox`, `securo`.
- [ ] **Hermes `pods/log` cluster-wide** : avec l'egress Internet et l'accès
      Gmail, la lecture des logs de tous les namespaces (qui peuvent contenir
      des secrets) ouvre une voie d'exfiltration. Restreindre à des `Role`
      sur quelques namespaces.
- [ ] **Supply chain** : images par digest, signature cosign, vérification à
      l'admission, Trivy bloquant (aujourd'hui rapport seul).
- [ ] **Policy-as-code en CI** : PSS, probes, resources, NetworkPolicy,
      interdiction de `:latest`.
- [ ] **oauth2-proxy** : restreindre `email-domain`/`allowed-group` au lieu de
      `*`.
- [ ] **Rate limiting Traefik** en complément de CrowdSec.
- [ ] **Traefik** : anti-affinité `required` ou `topologySpreadConstraints`
      (3 réplicas, aujourd'hui `preferred`).

## P2 — Exploitation

- [ ] **Découper l'app `media`** : 13 composants dans une seule Application.
      Factoriser `qbittorrent`/`qbittorrent-seed`.
- [ ] **Argo Rollouts** : installé, zéro `Rollout`. Déployer un canary sur une
      app stateless ou désinstaller l'application.
- [ ] **Probes** : sonarr, lidarr, prowlarr, tautulli ; liveness Hermes.
- [ ] **Alerting** : `CNPGBackupTooOld` ne couvre que `immich|securo` ;
      l'étendre à NetBox et CrowdSec. `ArgoCDAppNotSynced` n'exclut pas
      `traefik`, qui est pourtant en sync manuelle.
- [ ] **CrowdSec DB** : aucun `ScheduledBackup` CNPG. Acter le choix (données
      reconstructibles) ou ajouter un backup.
- [ ] **Stabilité monitoring** : `kube-state-metrics` a redémarré 14 fois en
      4 jours (exit 2), à investiguer.
- [ ] **Promtail → Grafana Alloy** : Promtail 3.5.1 est encore déployé.
- [ ] **ExternalDNS + Cloudflare** et **Gatus/blackbox** pour surveiller les
      URLs publiques.
- [ ] **Renovate** : `minimumReleaseAge`.
- [ ] **Talos et Kubernetes** : aucun manager Renovate ne suit `talosVersion`
      et `kubernetesVersion` dans `talos/prod/talconfig.yaml`.
- [ ] **CI** : actions GitHub épinglées par SHA, validation Talos, test
      d'admission kind/k3d.
- [ ] **NetBox** : finaliser les phases d'intégration (import Proxmox/TrueNAS,
      check IPAM, `docs/netbox.md`). Le socle OIDC + CNPG + sync est en place.
- [ ] **Nettoyage Longhorn** : 12 volumes `detached/unknown` sans PV à
      inventorier puis supprimer s'ils sont orphelins.
- [ ] **Namespaces vides** : `longhorn`, `traefik-forward-auth`, `cnpg`,
      `cloudnative-pg`, `cert-manager`, `cilium-secrets`, `loki`.
- [ ] **Traefik 43.0.0** (Traefik 3.8) après une période de cooling.

## P3 — Dette et conformité

- [ ] Renommer l'Application `traefik-forward-auth` en `oauth2-proxy`
      (cutover séparé du renommage). `preserveResourcesOnDeletion` est
      en place.
- [ ] Supprimer la branche `develop` sur le remote (trunk-based, plus utilisée).
- [ ] Talos : retirer `vm.nr_hugepages: 1024` si inutile, ajouter les limites
      inotify pour Plex/*arr.
- [ ] Chiffrement des disques Talos (LUKS2/TPM) et réflexion sur le
      chiffrement etcd au repos.
- [ ] State Terraform : backend chiffré + locking (aujourd'hui local).

## Fait

- [x] Clé age copiée hors ligne (confirmé le 2026-12-22).
- [x] Copie hors site chiffrée vers Backblaze B2 : backups (10 Gio) et photos
      (141 Gio), chaque nuit. Relecture par échantillon conforme le 2026-12-28
      (etcd, photos, CNPG, Longhorn).
- [x] Revue 2026-12-21 : `preserveResourcesOnDeletion` sur l'ApplicationSet,
      images épinglées tag complet + digest (vectorchord, valkey, python,
      postgres init CrowdSec, Redis Securo) et suivies par Renovate
      (`argocd/apps/**`, `imageName` CNPG), règle `fix(deps)` réparée,
      CrowdSec `updateMaxFailure: 5`, Traefik `readTimeout: 600s`,
      `make argocd` en plan relu puis apply, nettoyage syncOptions,
      commentaires et `scripts/hermes-migrate-pod.yaml`.
- [x] Backups CNPG Immich, Securo et NetBox (MinIO, rétention 14 j, WAL
      continu) ; restore Immich testé.
- [x] Backups Longhorn `critical-daily` (Hermes, attachments Securo,
      CrowdSec Web UI), rétention 7 j ; restore Hermes testé.
- [x] Backup etcd quotidien (zstd + age, 14 j), alertes sur échec et retard.
- [x] Alertmanager Telegram + Watchdog, Grafana admin via SOPS.
- [x] ArgoCD OIDC Pocket-ID + RBAC `admin`, admin local en break-glass.
- [x] oauth2-proxy : 2 réplicas, PDB, probes, NetworkPolicy ; migration
      forward-auth terminée.
- [x] AppProject explicite, branch protection, squash only, pas d'auto-merge.
- [x] CI complète : yamllint, SOPS, actionlint/shellcheck, Renovate, rendu de
      toutes les apps, kubeconform, Pluto, Terraform, gitleaks.
- [x] PSS partiel, LimitRanges, PriorityClass et PDB sur les composants
      critiques (ArgoCD repo-server, cert-manager, primaires CNPG, Traefik,
      Longhorn, metrics-server, oauth2-proxy).
- [x] NetworkPolicies sur argocd, auth, backup, crowdsec, hermes, netbox,
      securo.
- [x] CrowdSec agent + LAPI + Console + Web UI + bouncer Traefik v1.4.5 actif
      sur les routes publiques.
- [x] NetBox : OIDC, CNPG avec backup, sync Kubernetes toutes les 15 min.
- [x] Metrics Server, Goldilocks, Trivy Operator.
- [x] Stack media complète (Cmdarr inclus) et dimensionnée.
- [x] Traefik 42.4.3 / v3.7.20, Cilium 1.20.5, Talos 1.13.13, K8s 1.35.3.
- [x] Documentation bootstrap/testing/backup/upgrade/change-control/scripts.

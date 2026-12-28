# Roadmap & retrospective

> Revue 2026-12-10 — état vérifié sur le cluster prod. Le backlog détaillé et
> les cases à cocher sont dans `TODO.md`.

## Décision

Le cluster `dev` Docker est abandonné. Il ne permettait pas de reproduire la
stack prod (Talos, Cilium L2, Longhorn, GPU, NFS, données réelles) et il créait
un risque de toucher aux données de prod.

La cible est :

```
Prod (Talos bare metal)  — seul cluster permanent
CI (GitHub Actions)      — validation avant merge
Lab (kind/k3d)           — jetable, à la demande
Backups + restore        — filet de sécurité
```

Pas de staging permanent, pas de second ArgoCD, pas de données de prod dans un
cluster de test.

## État actuel (2026-12-10)

- **4 nœuds** Talos `v1.13.13`, Kubernetes `v1.35.3` : 1 control plane
  (`.30`) et 3 workers (`.40`, `.41`, `.42`).
- **21 Applications ArgoCD** : 18 en auto-sync `prune + selfHeal`, 3 en sync
  manuelle (`cilium`, `securo`, `traefik`).
- **Backups** : CNPG Immich/Securo/NetBox, Longhorn `critical-daily` et etcd
  quotidien, copie offsite chiffrée (B2). Pas de snapshots TrueNAS.
- **Auth** : Pocket-ID + oauth2-proxy sur la majorité des UI ; OIDC natif pour
  ArgoCD, Immich, Securo, Hermes, NetBox.
- **Réseau** : Cilium 1.20.5 (kube-proxy replacement, L2, Hubble) et Traefik
  `v3.7.20` en 3 réplicas.
- **Observabilité** : Prometheus, Grafana, Loki, Promtail, Alertmanager →
  Telegram.
- **Sécurité** : SOPS + Age + KSOPS, CrowdSec (bouncer actif), Trivy,
  Goldilocks, PSS partiel.
- **CI** : rendu de toutes les apps, kubeconform + CRDs, Pluto,
  actionlint/shellcheck, Terraform, SOPS, gitleaks, job agrégé.

## Ce qui fonctionne bien

- **GitOps** : ApplicationSet, auto-discovery des apps, ArgoCD OIDC/RBAC.
- **Un seul environnement** : moins de maintenance et moins de risques.
- **Secrets** : SOPS + Age + KSOPS, secret-scan en CI, rotation outillée.
- **Auth centralisée** : Pocket-ID + oauth2-proxy, exceptions documentées.
- **Observabilité** : métriques, logs, alertes Telegram et tableaux Grafana.
- **Stockage** : Longhorn pour les PVC RWO, NFS TrueNAS pour les médias et les
  photos.
- **Upgrades** : snapshots etcd, préflight Kubernetes/Talos, runbooks.
- **Change control** : PR obligatoire, checks requis, squash only, pas
  d'auto-merge.

## Risques critiques restants

### 1. Reprise après sinistre encore incomplète

Un seul control plane et un seul etcd. Le snapshot etcd est testé, pas le
restore complet. Les backups sont sur le même hôte Proxmox que TrueNAS ; la
copie hors site est en service, mais seulement relue par échantillon. Les photos et médias
NFS n'ont pas de snapshots ZFS.

### 2. Change control réel incomplet

L'auto-sync est le défaut : `longhorn`, `cloudnative-pg`, `cert-manager`,
`immich` et `monitoring` s'upgradent au merge. La règle « infra en sync
manuelle » n'est vraie que pour trois apps. Il manque aussi les sync waves,
`Prune=false` sur les ressources à données et les notifications ArgoCD.

### 3. Surface d'attaque non bornée

PSS absent sur `securo`, `traefik`, `cnpg-system` et `argo-rollouts`.
NetworkPolicies absentes sur `media`, `immich`, `monitoring`, `goldilocks`,
`trivy-system` et `argo-rollouts`. Les images sont majoritairement épinglées
par tag, sans digest ni signature, et Trivy ne bloque pas.

### 4. Dette opérationnelle

Longhorn `1.7.2` a plusieurs mineures de retard. Promtail est en fin de vie.
L'app `media` reste monolithique. Argo Rollouts est installé sans aucun
`Rollout`. Le bootstrap Talos/Cilium/ArgoCD n'est pas rejouable à blanc et le
state Terraform local contient des secrets en clair.

## Plan d'amélioration

### Phase 1 — Données et reprise (P0)

- [x] Copie offsite chiffrée, relue par échantillon.
- [ ] Restore complet (base + volume) depuis la copie offsite.
- [x] Clé age offline (gestionnaire de mots de passe + support hors ligne).
- [ ] Snapshots ZFS + réplication TrueNAS pour photos et médias.
- [ ] Policy MinIO restreinte au bucket `streamixs-backups`.
- [ ] Restore etcd sur cluster jetable et RTO mesuré.
- [ ] Décision 1 CP + restore ou 3 CP, avec RTO/RPO écrits.
- [ ] Restore NetBox testé ; décision pour la base CrowdSec.
- [ ] Alerte backup CNPG étendue à NetBox.

### Phase 2 — Change control (P0/P1)

- [ ] Passer Longhorn, CNPG, cert-manager et Immich en manuel ou sync window.
- [ ] Sync waves CNPG → bases, cert-manager → Traefik, monitoring → moniteurs.
- [ ] `Prune=false` sur CRDs, PVC/PV et clusters CNPG.
- [ ] Retirer ou sécuriser le hook PreDelete Longhorn.
- [ ] Notifications ArgoCD.
- [ ] Bootstrap rejouable sur lab, state Terraform sauvegardé et protégé.

### Phase 3 — Réduction de surface (P1)

- [ ] PSS sur les namespaces applicatifs restants.
- [ ] NetworkPolicies sur media, immich, monitoring, goldilocks, trivy et
      argo-rollouts.
- [ ] Images par digest, signature cosign et admission.
- [ ] Policy-as-code en CI (PSS, probes, resources, NetworkPolicy).
- [ ] Longhorn 1.7.2 → 1.8 → … avec backup et `preUpgradeChecker`.
- [ ] oauth2-proxy restreint à un groupe, rate limiting Traefik, anti-affinité
      Traefik.

### Phase 4 — Exploitation (P2)

- [ ] Découper l'app `media` et factoriser qbittorrent/qbittorrent-seed.
- [ ] Canary Argo Rollouts ou désinstallation.
- [ ] Probes manquantes et stabilité kube-state-metrics.
- [ ] Promtail → Grafana Alloy, ExternalDNS, Gatus/blackbox.
- [ ] Renovate (`minimumReleaseAge`, managers manquants) et CI (actions SHA,
      Talos, admission kind/k3d).
- [ ] NetBox : import Proxmox/TrueNAS, check IPAM, runbook.
- [ ] Nettoyage des volumes Longhorn orphelins et des namespaces vides.

### Phase 5 — Dette (P3)

- [ ] Renommage `traefik-forward-auth` → `oauth2-proxy`.
- [ ] Suppression des scripts de migration terminés.
- [ ] Réglages Talos (hugepages, inotify).
- [ ] Chiffrement des disques Talos et réflexion sur etcd au repos.
- [ ] Backend Terraform chiffré avec locking.

## Non-objectifs

- Maintenir un cluster `dev` ou `staging` permanent.
- Reproduire la stack prod à l'identique sur un laptop.
- Tester les données réelles dans un cluster de test.
- Déployer automatiquement les composants d'infrastructure sans revue.

## Règle de merge

- `main` protégée par un ruleset actif.
- Toute modification passe par une PR.
- Squash-merge uniquement.
- Checks CI obligatoires.
- Pas d'auto-merge : merge manuel après validation.
- Les composants d'infrastructure se synchronisent manuellement, avec backup
  et plan de rollback. C'est la cible ; l'écart actuel est suivi dans
  `TODO.md` et `docs/change-control.md`.

L'état exact des réglages GitHub et la procédure sont dans
`docs/change-control.md`.

## Cluster

Kubernetes cluster powered by **Talos Linux** + **ArgoCD** GitOps.

### Architecture

```
Talos Linux (OS) → Cilium (CNI) → ArgoCD (GitOps) → Apps
```

Un seul environnement permanent : **prod**. Le lab de test est jetable
(`kind`/`k3d`) et n'est jamais synchronisé avec les apps de prod.

| Env | Infra | Control planes | Workers |
|-----|-------|----------------|---------|
| prod | Mini PCs (bare metal) | 1 | 3 |

### Prerequisites

```bash
brew install siderolabs/tap/talosctl budimanjojo/tap/talhelper helm \
  kubernetes-cli terraform sops age yq jq
```

La clé age doit être présente dans `.config/age.agekey` avant de générer les
secrets Talos.

### Bootstrap prod (manuel)

```bash
make bootstrap                    # affiche la procédure
make talos-gen-secret             # génère + chiffre les secrets Talos
make talos-gen                    # génère les machine configs
# appliquer les configs avec talosctl apply-config sur chaque node
# puis talosctl bootstrap sur le premier control plane

make cilium                       # CNI Cilium (avant ArgoCD, pour les CRDs)
make argocd                       # ArgoCD via Terraform
make gitops                       # AppProject + ApplicationSet
make status                       # nodes + pods
```

Sans `make gitops`, ArgoCD est installé mais aucune Application n'est créée.
La procédure détaillée et les commandes `talosctl` exactes sont dans
[`docs/bootstrap-prod.md`](docs/bootstrap-prod.md).

### Structure

- `talos/prod/` — configs Talos prod (talhelper)
- `terraform/` — installation ArgoCD + secrets de bootstrap (age, OIDC)
- `argocd/apps/` — Applications gérées par ArgoCD
- `argocd/base/` — bases Kustomize (media, cert-manager, etc.)
- `argocd/bootstrap/` — ApplicationSet + projets
- `docs/` — runbooks et inventaire (bootstrap, testing, backup, upgrades)

### Opérations

- [`docs/bootstrap-prod.md`](docs/bootstrap-prod.md) — reconstruction du cluster.
- [`docs/testing.md`](docs/testing.md) — validation avant merge.
- [`docs/backup-restore.md`](docs/backup-restore.md) — état des backups et restore.
- [`docs/upgrade-runbook.md`](docs/upgrade-runbook.md) — upgrades Talos/K8s/Cilium/Longhorn/CNPG.
- [`docs/change-control.md`](docs/change-control.md) — PR, squash, auto-sync réel et sync manuelle.
- [`docs/oauth2-proxy-migration.md`](docs/oauth2-proxy-migration.md) — migration forward-auth → oauth2-proxy (terminée).
- [`docs/monitoring-alerting.md`](docs/monitoring-alerting.md) — Alertmanager → Telegram et accès Grafana.
- [`docs/argocd-oidc.md`](docs/argocd-oidc.md) — OIDC Pocket-ID et RBAC ArgoCD.
- [`docs/network-policies.md`](docs/network-policies.md) — CiliumNetworkPolicy et PSS.
- [`docs/inventory.md`](docs/inventory.md) — nœuds, IPs, domaines, ports.
- [`docs/resource-guardrails.md`](docs/resource-guardrails.md) — requests, limites, LimitRange et dimensionnement.
- [`docs/scripts.md`](docs/scripts.md) — rotation ArgoCD/SOPS.
- [`docs/hardlinks-media.md`](docs/hardlinks-media.md) — montage NFS unique, hardlinks et permissions.
- [`docs/crowdsec.md`](docs/crowdsec.md) — CrowdSec, CNPG, Console, Web UI et bouncer Traefik.
- [`docs/goldilocks.md`](docs/goldilocks.md) — recommandations VPA en lecture seule.
- [`docs/trivy.md`](docs/trivy.md) — vulnérabilités images, config audit et secrets.
- [`docs/netbox-plan.md`](docs/netbox-plan.md) — NetBox CMDB/IPAM, état et intégrations.

### Storage (TrueNAS)

- **NFS statique** sur TrueNAS `192.168.1.10` :
  - `/mnt/data/media` → `media-pv` (9 Ti, RWX) pour films/séries/musique,
  - `/mnt/data/photos` → `immich-library-pv` (2 Ti, RWX) pour Immich.
- **Longhorn** pour les PVC RWO de configuration (2 réplicas sur les workers).

Les PV NFS sont déclarés dans `argocd/base/media-pvc/media-pv.yaml` et
`argocd/base/immich/immich-library-pv.yaml`. Il n'y a plus de democratic-csi
dans le repo.

### Secrets

Managed with SOPS + Age. Key at `.config/age.agekey` (gitignored).

**Sauvegarder cette clé offline** : sans elle, tous les secrets SOPS sont
irrécupérables. Le state Terraform contient aussi une copie de la clé et le
mot de passe admin initial ; voir [`terraform/STATE.md`](terraform/STATE.md).

### Workflow (trunk-based)

- **`main`** est la seule branche long-running. ArgoCD lit `main`.
- Tout passe par PR (feature, fix, chore, Renovate) → squash-merge sur `main`.
- **Conventional Commits requis** dans les titres de PR : `feat:`, `fix:`, `chore:`, `feat!:` (breaking), etc.
- Le workflow est : PR obligatoire, checks requis, squash only, pas de force
  push, merge manuel. L'état exact des réglages GitHub et la procédure sont
  dans [`docs/change-control.md`](docs/change-control.md).

### Testing avant merge

- La CI valide sur chaque PR : `yamllint`, `SOPS check`, vérification de
  l'AppProject, `actionlint`/`shellcheck`, `renovate-config-validator`, rendu
  de **toutes** les apps (KSOPS inclus), `kubeconform` avec schémas CRD,
  `Pluto`, Terraform et `gitleaks`.
- Le job agrégé `all-kustomize` sert de gate global pour la branch protection.
- Un lab `kind`/`k3d` peut être créé à la demande pour un test applicatif ;
  il n'est pas un environnement permanent.
- Les angles morts restants (validation Talos, test d'admission kind, actions
  non épinglées SHA) et la checklist sont dans [`docs/testing.md`](docs/testing.md).

### Releases (automatique)

[release-please](https://github.com/googleapis/release-please) maintient une *Release PR* permanente. Elle accumule les commits depuis le dernier tag :

- `feat:` → bump **minor**
- `fix:` / `perf:` → bump **patch**
- `feat!:` ou `BREAKING CHANGE:` → bump **major**

Quand tu merges la Release PR, release-please crée automatiquement le tag `vX.Y.Z`, met à jour `CHANGELOG.md` et publie une GitHub Release. Pas de tagging manuel.

### Dependency updates

[Renovate Bot](https://www.mend.io/renovate/) ouvre des PRs ciblant `main` pour bumper les images Docker, les charts Helm (`kustomize.helmCharts`), les actions GitHub et la version de gitleaks. Config dans [`.github/renovate.json5`](.github/renovate.json5).

- **Aucun auto-merge** : les PR Renovate sont mergées manuellement après
  validation. Même un patch noté « validé » par la CI n'est pas mergé
  automatiquement.
- **Patches / minor / major** : PR à valider manuellement.
- **Talos / Kubernetes / installer Sidero** : exclus, upgrade pilote via `make k8s-upgrade-check` + `make etcd-backup`.
- **Schedule** : nuits de semaine (apres 22h) + weekends, fuseau Europe/Paris.
- La politique de commit des bumps est définie dans `.github/renovate.json5`.

Une *Dependency Dashboard* (issue auto-creee par Renovate) liste les PRs en cours et les bumps en attente.

Activation : installer [l'app Mend Renovate](https://github.com/apps/renovate) sur le repo `streamixs/cluster`.

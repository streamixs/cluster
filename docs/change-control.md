# Change control

## Principes

- Un seul environnement permanent : `prod`.
- Aucune modification directe sur `main`.
- Toute modification passe par une branche + PR.
- Merge uniquement en **squash**.
- Merge manuel après validation : pas d'auto-merge.
- Règle cible : les composants d'infrastructure se synchronisent manuellement
  ou dans une sync window, avec backup et rollback. L'écart avec l'état réel
  est décrit ci-dessous.

## État GitHub actuel

À la date de rédaction :

- `allow_merge_commit: false`
- `allow_rebase_merge: false`
- `allow_squash_merge: true`
- titre de squash : `PR_TITLE`
- message de squash : `PR_BODY`
- `allow_auto_merge: false`
- les branches ne sont pas supprimées après merge (choix assumé)
- ruleset `main` **actif** :
  - PR obligatoire,
  - checks requis : `YAML lint`, `SOPS check`, `Detect secrets`,
    `all-kustomize`, `Terraform validate`, `Actionlint + ShellCheck`,
    `Renovate config`,
  - pas de force push ni suppression,
  - historique linéaire,
  - squash uniquement, avec titre de PR.

## Auto-sync : état réel (2026-12-10)

L'ApplicationSet active `prune + selfHeal` par défaut. Quatre Applications
seulement sont exemptées via `ignoreApplicationDifferences` :

- `cilium`
- `securo`
- `traefik`
- `longhorn` (ajouté le 2026-12-21 pour la campagne d'upgrade 1.7 → 1.13)

Toutes les autres, y compris `cloudnative-pg`, `cert-manager`,
`immich`, `monitoring` et `media`, se synchronisent au merge. Conséquence
directe : **merger une PR Renovate sur un de ces composants déclenche le
déploiement immédiat**.

| Application | Aujourd'hui | Cible |
|---|---|---|
| `cilium` | manuelle | manuelle |
| `securo` | manuelle | manuelle |
| `traefik` | manuelle | manuelle |
| `longhorn` | exemptée, auto-sync à couper | manuelle / sync window |
| `cloudnative-pg` | auto-sync | manuelle / sync window |
| `cert-manager` | auto-sync | manuelle / sync window |
| `immich` | auto-sync | manuelle / sync window |
| `monitoring` | auto-sync | sync window |
| `media` | auto-sync | auto-sync |
| `traefik-forward-auth` | auto-sync | auto-sync |

Tant que l'écart n'est pas corrigé, prévoir l'exemption dans l'ApplicationSet
avant un upgrade d'infrastructure. Pour les apps non listées dans
`ignoreApplicationDifferences`, couper l'auto-sync depuis `kubectl` ne tient
pas : l'ApplicationSet rétablit le template en quelques secondes. Les trois
apps exemptées (`cilium`, `securo`, `traefik`, `longhorn`) peuvent, elles,
être basculées depuis `kubectl` sans être écrasées :

```bash
# Couper l'auto-sync
kubectl -n argocd patch application longhorn --type json \
  -p '[{"op":"remove","path":"/spec/syncPolicy/automated"}]'
# Le rétablir
kubectl -n argocd patch application longhorn --type merge \
  -p '{"spec":{"syncPolicy":{"automated":{"prune":true,"selfHeal":true}}}}'
```

## Ressources à données

À protéger avec `argocd.argoproj.io/sync-options: Prune=false` :

- CRDs,
- PVC/PV,
- `Cluster` CNPG,
- ressources Longhorn critiques.

Ne jamais laisser ArgoCD pruner un CRD ou un PVC sans revue explicite.

## Checklist PR

- [ ] Titre de PR conventionnel (`feat:`, `fix:`, `chore:`...).
- [ ] `yamllint` passe.
- [ ] `kustomize build` passe pour les apps modifiées.
- [ ] `terraform fmt/validate` si `terraform/` est modifié.
- [ ] Secrets SOPS uniquement.
- [ ] Images épinglées.
- [ ] Diff ArgoCD relu pour l'infra.
- [ ] Backup pris si risqué.
- [ ] Plan de rollback écrit.
- [ ] Label `risk/high` / `needs-backup` / `needs-manual-sync` si applicable.

## Urgence

Si une app est cassée en prod :

1. Couper l'auto-sync de l'app concernée (si elle est en auto-sync).
2. Sauvegarder l'état utile (logs, événements, snapshot si possible).
3. Corriger via PR ou revert Git.
4. Remettre l'auto-sync après stabilisation.
5. Documenter l'incident.

## Releases

`release-please` maintient une Release PR. La politique de release des bumps
Renovate n'est pas encore tranchée : `fix(deps)` crée une release, `chore(deps)`
la masque. Ne pas changer cette politique sans décision explicite.

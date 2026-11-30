#!/usr/bin/env bash
#
# Vérifie que l'AppProject platform couvre bien toutes les Applications
# découvertes par l'ApplicationSet et tous les repos Helm utilisés par les
# kustomizations. C'est le contrôle qui manquait quand CrowdSec a échoué avec
# un InvalidSpecError (destination absente du projet live).
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"

if ! python3 -c 'import yaml' >/dev/null 2>&1; then
  echo "ERREUR: PyYAML manquant (pip install PyYAML)" >&2
  exit 1
fi

python3 - "$root" <<'PY'
import pathlib
import sys

import yaml

root = pathlib.Path(sys.argv[1])
project_path = root / "argocd/projects/platform.yaml"
project = yaml.safe_load(project_path.read_text())
destinations = {d["namespace"] for d in project["spec"]["destinations"]}
source_repos = {r.rstrip("/") for r in project["spec"]["sourceRepos"]}

errors = []

apps_dir = root / "argocd/apps"
app_names = sorted(p.parent.name for p in apps_dir.glob("*/kustomization.yaml"))
for app in app_names:
    if app not in destinations:
        errors.append(
            f"{app}: destination absente de {project_path.relative_to(root)}"
        )

for path in sorted((root / "argocd").rglob("kustomization.yaml")):
    if "charts" in path.parts:
        continue
    data = yaml.safe_load(path.read_text()) or {}
    for chart in data.get("helmCharts", []) or []:
        repo = chart.get("repo")
        if repo and repo.rstrip("/") not in source_repos:
            errors.append(
                f"{path.relative_to(root)}: repo Helm {repo} absent de sourceRepos"
            )

# Le repo-server est en deny-by-default : chaque depot Helm doit aussi etre
# autorise dans sa NetworkPolicy egress. Sans ce controle, l'AppProject passe
# mais ArgoCD reste bloque sur un timeout de telechargement du chart.
from urllib.parse import urlparse

networkpolicy_path = root / "argocd/apps/argocd/networkpolicies.yaml"
networkpolicies = [
    doc
    for doc in yaml.safe_load_all(networkpolicy_path.read_text())
    if doc
]
repo_server = next(
    doc
    for doc in networkpolicies
    if doc.get("kind") == "CiliumNetworkPolicy"
    and doc.get("metadata", {}).get("name") == "argocd-repo-server"
)
allowed_fqdns = set()
for rule in repo_server["spec"].get("egress", []) or []:
    for fqdn in rule.get("toFQDNs", []) or []:
        if "matchName" in fqdn:
            allowed_fqdns.add(fqdn["matchName"])

for repo in sorted(source_repos):
    host = urlparse(repo).hostname
    if host and host not in allowed_fqdns:
        errors.append(
            f"{repo}: host {host} absent des toFQDNs de argocd-repo-server"
        )

if errors:
    for error in errors:
        print(f"ERREUR: {error}", file=sys.stderr)
    sys.exit(1)

print(f"OK: {len(app_names)} apps, destinations et sources Helm valides")
PY

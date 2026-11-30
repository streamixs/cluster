# Trivy Operator

Scan continu des images et de la configuration des workloads du cluster.

- Namespace : `trivy-system`
- Chart : `trivy-operator` 0.38.1 (operator 0.36.1, Trivy 0.76.1)
- Serveur Trivy intégré : cache de la DB dans un PVC Longhorn 5 Gi
- Dashboard : Grafana → `Trivy Operator - Vulnerabilities`
- Pas d'ingress dédié : les rapports sont des CRDs, le dashboard passe par Grafana

## Périmètre

Namespaces scannés :

`media`, `immich`, `securo`, `hermes`, `crowdsec`, `monitoring`, `auth`,
`traefik`, `argocd`, `external-services`, `goldilocks`.

Scanners actifs :

- vulnérabilités d'images (`CRITICAL` et `HIGH`, uniquement les CVE corrigées) ;
- configuration audit ;
- secrets exposés.

Désactivés : scan de nœuds, compliance cluster, RBAC assessment, infra
assessment, SBOM. Ils nécessitent des accès privilégiés ou produisent beaucoup
de bruit pour ce cluster.

## Consulter les résultats

```bash
export KUBECONFIG=~/.talos/kubeconfig-prod

# Vulnérabilités par workload
kubectl get vulnerabilityreports -A
kubectl get vulnerabilityreports -n media -o wide

# Détail d'un rapport
kubectl get vulnerabilityreport -n media <nom> -o yaml

# Audit de configuration et secrets exposés
kubectl get configauditreports -A
kubectl get exposedsecretreports -A
```

Le dashboard Grafana agrège les métriques `trivy_image_vulnerabilities`,
`trivy_resource_configaudits` et `trivy_image_exposedsecrets`.

## Limites

- Les rapports sont conservés 7 jours (`scannerReportTTL: 168h`).
- Les images sans correctif sont ignorées (`ignoreUnfixed: true`) pour réduire
  le bruit ; passer à `false` pour un audit exhaustif.
- Les scan jobs tournent dans `trivy-system` avec une concurrence de 4 et un
  TTL de 2 min. Le limit checker compte aussi les jobs terminés : sans TTL
  court, le premier lot bloquerait les suivants. Le premier scan complet peut
  prendre du temps.
- Le PVC du serveur Trivy contient uniquement la base de vulnérabilités,
  reconstructible : il n'est pas dans le backup Longhorn critique.

## Dépannage

```bash
kubectl -n trivy-system get deploy,statefulset,pods,pvc
kubectl -n trivy-system logs deploy/trivy-operator --tail=100
kubectl -n trivy-system logs statefulset/trivy-server --tail=100
kubectl get jobs -n trivy-system
```

- **Aucun rapport** : vérifier `targetNamespaces`, les logs de l'operator et que
  les scan jobs ne sont pas bloqués par une NetworkPolicy.
- **Scan job en erreur** : vérifier le pull de l'image cible et l'accès au
  registre ; les images publiques passent par Internet.
- **Dashboard vide** : vérifier le ServiceMonitor `trivy-operator` et la
  datasource Prometheus dans Grafana.

# Goldilocks / VPA

Goldilocks expose les recommandations du Vertical Pod Autoscaler (VPA) pour
ajuster les requests/limits CPU et mémoire.

- URL : `https://goldilocks.streamixs.com` (forward-auth + CrowdSec)
- Namespace : `goldilocks`
- Chart : `goldilocks` 11.3.2, sous-chart VPA 5.2.0
- Recommender : `registry.k8s.io/autoscaling/vpa-recommender:1.7.1`
- Prérequis : metrics-server (`metrics.k8s.io`), installé séparément

## Mode recommandation uniquement

Le chart active uniquement le **recommender**. L'updater et l'admission
controller VPA sont désactivés, et Goldilocks crée les objets VPA avec
`updateMode: Off` par défaut.

Aucun pod n'est redimensionné automatiquement : les recommandations sont
informatives. Pour les appliquer, modifier les `resources` du Deployment dans
le repo, passer une PR et laisser ArgoCD sync.

Ne pas activer l'updater ni l'admission controller sans fenêtre de maintenance :
ils peuvent redémarrer ou évincer des pods.

## Périmètre

`controller.flags.on-by-default: "true"` crée des VPA dans tous les namespaces,
sans label `goldilocks.fairwinds.com/enabled`. Le dashboard affiche les mêmes
namespaces.

Pour exclure un namespace, ajouter un flag au controller, par exemple :

```yaml
controller:
  flags:
    on-by-default: "true"
    exclude-namespaces: "kube-system,longhorn-system"
```

Vérifier les flags disponibles dans la version de Goldilocks avant de modifier.

## Consulter les recommandations

```bash
export KUBECONFIG=~/.talos/kubeconfig-prod
kubectl get vpa -A
kubectl describe vpa -n media <nom-du-vpa>
```

Le nom suit généralement `goldilocks-<deployment>-<container>`. La section
`status.recommendation.containerRecommendations` donne les cibles
`lowerBound`, `target` et `upperBound`.

Dashboard :

```text
https://goldilocks.streamixs.com
```

## Dépannage

```bash
kubectl -n goldilocks get deploy,pods,svc
kubectl -n goldilocks logs deploy/goldilocks-controller --tail=100
kubectl -n goldilocks logs deploy/goldilocks-dashboard --tail=100
kubectl -n goldilocks logs deploy/goldilocks-vpa-recommender --tail=100
```

- **Aucun VPA créé** : vérifier le flag `on-by-default` du controller et les
  logs du controller.
- **Recommandations vides** : vérifier `kubectl top nodes`, l'APIService
  `v1beta1.metrics.k8s.io` et les logs du recommender.
- **Dashboard 404/502** : vérifier le Service `goldilocks-dashboard` (port 80)
  et l'IngressRoute `goldilocks`.

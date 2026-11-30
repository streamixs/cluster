# CrowdSec Web UI

Interface d'administration et d'observation pour la LAPI CrowdSec du cluster.

- URL : `https://crowdsec.streamixs.com`
- Namespace : `crowdsec`
- Image : `ghcr.io/theduffman85/crowdsec-web-ui:2026.11.13`
- Données : PVC Longhorn `crowdsec-web-ui-data` (SQLite dans `/app/data`)
- Auth : `forward-auth` Pocket-ID + compte admin local de l'application
- Backup : PVC rattaché au `RecurringJob` Longhorn `critical-daily`

## Premier admin

Le Job ArgoCD `crowdsec-web-ui-bootstrap` (hook `PostSync`) attend que
l'application réponde sur `/api/health`, puis crée le premier compte admin via
`POST /api/auth/setup`. Il ne fait rien si un compte existe déjà.

Les identifiants sont dans le Secret SOPS
`argocd/base/crowdsec-web-ui/secrets/crowdsec-web-ui-secrets.yaml` :

```bash
SOPS_AGE_KEY_FILE="$PWD/.config/age.agekey" \
  sops -d argocd/base/crowdsec-web-ui/secrets/crowdsec-web-ui-secrets.yaml \
  | yq -r '.stringData["admin-username"]'

SOPS_AGE_KEY_FILE="$PWD/.config/age.agekey" \
  sops -d argocd/base/crowdsec-web-ui/secrets/crowdsec-web-ui-secrets.yaml \
  | yq -r '.stringData["admin-password"]'
```

Changer le mot de passe dans l'UI après la première connexion, puis ajouter une
passkey ou un TOTP. Le Secret SOPS reste le mot de passe de secours.

Si le Job échoue :

```bash
kubectl --kubeconfig ~/.talos/kubeconfig-prod -n crowdsec get jobs,pods
kubectl --kubeconfig ~/.talos/kubeconfig-prod -n crowdsec logs job/crowdsec-web-ui-bootstrap
```

## Enregistrement LAPI

L'UI utilise un machine account CrowdSec dédié, `crowdsec-web-ui`, avec le mot
de passe `lapi-password` du Secret SOPS. Il est déjà enregistré, mais la
commande de re-création est :

```bash
LAPI_PASSWORD=$(SOPS_AGE_KEY_FILE="$PWD/.config/age.agekey" \
  sops -d argocd/base/crowdsec-web-ui/secrets/crowdsec-web-ui-secrets.yaml \
  | yq -r '.stringData["lapi-password"]')

kubectl --kubeconfig ~/.talos/kubeconfig-prod -n crowdsec \
  exec deploy/crowdsec-lapi -- \
  cscli machines add crowdsec-web-ui --password "$LAPI_PASSWORD" -f /dev/null
```

Vérifier :

```bash
kubectl --kubeconfig ~/.talos/kubeconfig-prod -n crowdsec \
  exec deploy/crowdsec-lapi -- cscli machines list
```

Ne pas afficher le mot de passe dans les logs ou l'historique shell.

## Secret LAPI stable

Le chart CrowdSec génère `csLapiSecret` et `registrationToken` avec
`randAscii`/`randAlphaNum` quand son `lookup` ne trouve pas le Secret. ArgoCD
rend les manifests hors cluster : `lookup` renvoie toujours vide. Le Secret
changerait donc à chaque sync, le checksum du Deployment LAPI aussi, et la LAPI
redémarrerait en boucle.

Ces deux valeurs sont épinglées dans
`argocd/apps/crowdsec/secrets/lapi-secrets.yaml` (SOPS/KSOPS) et le chart les
consomme via `secrets.externalSecret.name: crowdsec-lapi-secrets`. Ne pas
supprimer ce Secret : les agents et le plugin Traefik en dépendent.

## OIDC Pocket-ID (étape suivante)

L'UI supporte OIDC nativement. Pour remplacer progressivement `forward-auth` :

1. Créer un client OIDC `crowdsec-web-ui` dans Pocket-ID avec le callback
   `https://crowdsec.streamixs.com/api/auth/oidc/callback`.
2. Ajouter au Secret SOPS la clé `oidc-client-secret`.
3. Ajouter les variables dans le Deployment :
   - `CONFIG_AUTH_OIDC_ISSUER_URL=https://auth.streamixs.com`
   - `CONFIG_AUTH_OIDC_CLIENT_ID=crowdsec-web-ui`
   - `CONFIG_AUTH_OIDC_CLIENT_SECRET` depuis le Secret
   - `CONFIG_AUTH_OIDC_SCOPE=openid profile email`
   - `CONFIG_AUTH_OIDC_GROUPS_CLAIM=groups`
   - `CONFIG_AUTH_OIDC_ADMIN_GROUPS=[admin]`
   - `CONFIG_AUTH_OIDC_UNMATCHED_ROLE=deny`
4. Tester la connexion OIDC, puis retirer le middleware `forward-auth` de
   l'IngressRoute. Garder l'admin local comme secours.

## Données et rétention

- `state.db` : comptes, passkeys, filtres sauvegardés, règles de notification,
  réglages. À sauvegarder.
- `statistics.db` : historique agrégé, rétention 30 jours.
- `cache.db` : cache des alertes/décisions, reconstructible depuis la LAPI.

Le PVC est inclus dans le backup Longhorn `critical-daily` (03:00, 7 backups).
La perte de l'UI ne perd pas les décisions CrowdSec : elles restent dans la
LAPI/PostgreSQL.

## Dépannage

```bash
kubectl --kubeconfig ~/.talos/kubeconfig-prod -n crowdsec \
  get deploy,pods,pvc,cronjob
kubectl --kubeconfig ~/.talos/kubeconfig-prod -n crowdsec \
  logs deploy/crowdsec-web-ui --tail=200
kubectl --kubeconfig ~/.talos/kubeconfig-prod -n crowdsec \
  get events --sort-by=.lastTimestamp | tail -20
```

- **LAPI offline** : vérifier le machine account et la NetworkPolicy
  `crowdsec-lapi` (ports 8080/6060 depuis `crowdsec-web-ui`).
- **Setup déjà complété** : le Job bootstrap est un no-op ; se connecter avec
  l'admin existant.
- **`forward-auth` en boucle** : vérifier le middleware `auth/forward-auth` et
  le client `oauth2-proxy` Pocket-ID.

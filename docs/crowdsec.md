# CrowdSec

CrowdSec analyse les logs Traefik et produit des decisions (bans) a partir de
scenarios locaux et, apres enrolement, des blocklists communautaires.

Le deploiement actuel combine **detection et blocage** : l'agent et le LAPI
produisent des decisions, et le middleware Traefik `crowdsec-bouncer` les
applique sur toutes les IngressRoutes publiques. Le plugin communautaire
`maxlerebourg/crowdsec-bouncer-traefik-plugin` `v1.4.5` est monte dans
Traefik ; le middleware est place **avant** `forward-auth` pour bloquer l'IP
avant l'authentification.

En mode `stream`, le plugin garde en cache les IP bannies et interroge le LAPI
toutes les 60 s, sans appel par requete.

## Architecture

| Composant | Role |
|---|---|
| `crowdsec-agent` | DaemonSet, lit `/var/log` de l'hote et parse les logs Traefik |
| `crowdsec-lapi` | Local API, decisions et enrolement Console |
| `crowdsec-db` | Cluster CloudNativePG 2 instances, base `crowdsec` |
| `crowdsec-service` | Service interne du LAPI, port `8080` |
| `crowdsec-agent-service` | Metriques agent, port `6060` |

Le namespace `crowdsec` est en PSS `privileged` : l'agent a besoin de monter
`/var/log` en `hostPath` pour lire les logs des pods Traefik. Le LAPI et la
base ne montent pas l'hote.

Les NetworkPolicies limitent :

- LAPI `8080` : agent CrowdSec, bouncer Traefik, sondes locales ;
- LAPI `6060` et agent `6060` : Prometheus ;
- base `5432` : LAPI, replication CNPG, operateur `cnpg-system` ;
- sorties LAPI/agent : DNS, PostgreSQL, et Internet `443` pour le Console,
  le Hub et les blocklists.

## Secrets SOPS

Le fichier `argocd/apps/crowdsec/secrets/crowdsec-keys.yaml` contient la cle
d'enrolement Console. Il est chiffre avec SOPS et decrypte par KSOPS.

Pour renseigner la cle :

```bash
SOPS_AGE_KEY_FILE=.config/age.agekey \
  sops edit argocd/apps/crowdsec/secrets/crowdsec-keys.yaml
```

Remplacer `ENROLL_KEY: ""` par la clé copiée depuis
<https://app.crowdsec.net>, puis commit + sync ArgoCD. Le pod LAPI doit être
redémarré pour relire l'environnement :

```bash
kubectl -n crowdsec rollout restart deploy/crowdsec-lapi
```

Sans cle, l'engine demarre quand meme et detecte en local ; il ne s'enrole
pas et ne recupere pas les blocklists.

Le mot de passe PostgreSQL n'est pas dans Git : CloudNativePG genere le
Secret `crowdsec-db-app` et le chart CrowdSec lit `DB_PASSWORD` dedans.

## Verifier

```bash
kubectl -n crowdsec get pods
kubectl -n crowdsec get cluster crowdsec-db

# Etat de l'engine et des decisions
kubectl -n crowdsec exec deploy/crowdsec-lapi -- cscli metrics
kubectl -n crowdsec exec deploy/crowdsec-lapi -- cscli decisions list
kubectl -n crowdsec exec deploy/crowdsec-lapi -- cscli alerts list

# Console / blocklists (apres enrolement)
kubectl -n crowdsec exec deploy/crowdsec-lapi -- cscli capi status
kubectl -n crowdsec exec deploy/crowdsec-lapi -- cscli console status
```

Les logs de l'agent et du LAPI :

```bash
kubectl -n crowdsec logs ds/crowdsec-agent --tail=100
kubectl -n crowdsec logs deploy/crowdsec-lapi --tail=100
```

Pour tester une decision, utiliser une IP de test (elle sera bloquee) :

```bash
kubectl -n crowdsec exec deploy/crowdsec-lapi -- \
  cscli decisions add --ip 203.0.113.10 --duration 1h --reason test
kubectl -n crowdsec exec deploy/crowdsec-lapi -- \
  cscli decisions delete --ip 203.0.113.10
```

## Blocklists

L'enrolement Console est necessaire pour les blocklists communautaires. Apres
avoir ajoute `ENROLL_KEY` et redemarre le LAPI :

1. verifier que l'engine apparait dans <https://app.crowdsec.net> ;
2. activer les blocklists voulues dans la Console ;
3. controler avec `cscli capi status` et `cscli decisions list`.

Les decisions sont stockees dans PostgreSQL. Elles restent reconstructibles :
la configuration et la cle d'enrolement sont dans Git/SOPS.

## Bouncer Traefik (actif)

Le bouncer est installe et attache a **toutes les IngressRoutes publiques** :
ArgoCD, auth/oauth, media, monitoring, Immich, Plex, Securo, Hermes, TrueNAS,
Home Assistant.

- plugin communautaire `maxlerebourg/crowdsec-bouncer-traefik-plugin`
  version `v1.4.5` dans les valeurs Traefik ;
- Secret SOPS `crowdsec-bouncer-key` monte dans le pod Traefik ;
- Middleware `traefik.io/v1alpha1` `crowdsec-bouncer` dans le namespace
  `crowdsec`, en mode `stream` avec `crowdsecLapiKeyFile` ;
- cle `BOUNCER_KEY_traefik` dans `crowdsec-keys`, partagee avec le plugin ;
- LAPI enregistre le bouncer `traefik` (verifier avec
  `cscli bouncers list`).

Le middleware est place **avant** `forward-auth` pour bloquer l'IP avant
l'authentification :

```yaml
middlewares:
  - name: crowdsec-bouncer
    namespace: crowdsec
  - name: forward-auth
    namespace: auth
```

Les routes sans `forward-auth` (ArgoCD, Immich, Plex, Hermes, Securo, etc.)
ont le bouncer seul.

Verifier que les routes repondent toujours, que le plugin est chargé
(`kubectl -n traefik logs deploy/traefik`) et que le bouncer apparait dans
`cscli bouncers list` avec un `Last API pull` recent.

Le plugin est communautaire, pas first-party CrowdSec. Les IP privees sont
couvertes par le parser `whitelists` deja installe par les collections de
base ; les decisions doivent rester consultables et supprimables avec
`cscli`.

## Source IP

Le DNS pointe directement sur l'IP publique de la box, sans proxy Cloudflare.
Traefik voit donc la vraie IP cliente dans ses access logs, et CrowdSec
travaille sur cette IP.

Si un proxy ou Cloudflare est ajoute devant Traefik, il faudra configurer
`forwardedHeaders.trustedIPs` cote Traefik et
`forwardedHeadersTrustedIps` cote plugin, sinon toutes les requetes
ressembleront a l'IP du proxy.

## Whitelist IP maison

L'IP publique de la maison et le CIDR LAN `192.168.1.0/24` sont whitelistes
dans `argocd/apps/crowdsec/values.yaml`, parser
`streamixs/home-whitelist` (`config.parsers.s02-enrich`).

Si la box change d'IP publique, mettre a jour la valeur et sync l'app
`crowdsec`. Sans ce whitelist, un onglet applicatif obsolete qui appelle des
URLs supprimees peut generer des 404, declencher
`crowdsecurity/http-probing` et bannir toute la maison.

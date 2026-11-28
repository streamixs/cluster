# HolyArrs

HolyArrs est une application unique qui remplace Sonarr, Radarr, Lidarr,
Prowlarr, Bazarr et Seerr/Overseerr. Elle tourne dans le namespace `media`,
partage la NFS `media-pvc` et utilise un PVC de config Longhorn dédié.

## Accès

- URL : `https://holyarrs.streamixs.com`
- Authentification native HolyArrs (owner + invitations). Pas de
  `forward-auth`, pour que les invités puissent demander sans compte
  Pocket-ID.
- Le compte owner est créé au premier démarrage depuis le Secret SOPS
  `holyarrs-secret` (clé `owner-password`), avec le nom `owner`.

Récupérer le mot de passe initial :

```bash
SOPS_AGE_KEY_FILE=.config/age.agekey \
  sops -d argocd/base/holyarrs/secrets/holyarrs-secret.yaml \
  | yq -r '.stringData.owner-password'
```

Ou depuis le cluster :

```bash
kubectl -n media get secret holyarrs-secret \
  -o jsonpath='{.data.owner-password}' | base64 -d; echo
```

Le Secret SOPS ne sert qu'à la création initiale : une fois l'owner créé, il
est ignoré. Changer le mot de passe dans **Settings > My account**.

## OIDC Pocket-ID (optionnel)

Dans **Settings > Sign-in and security > Single sign-on** :

- issuer : `https://auth.streamixs.com`
- callback : `https://holyarrs.streamixs.com/api/v1/auth/oidc/callback`
- créer un client OIDC dédié dans Pocket-ID ;
- activer l'option « fournisseur sur le réseau privé » si Pocket-ID est résolu
  en `192.168.1.4` ;
- se connecter avec le mot de passe owner, puis **My account > Linked
  sign-ins > Link > Single sign-on**.

Garder le mot de passe owner comme accès de secours. OIDC ne crée jamais
l'owner et ne remplace pas ce mot de passe.

## Bibliothèques et import

Le partage NFS est monté **une seule fois** à `/data`, pas en subPaths
séparés :

| Conteneur HolyArrs | NFS |
|---|---|
| `/data` | `media-pvc` (partage complet) |

HolyArrs voit donc `/data/movies`, `/data/tv`, `/data/music` et
`/data/downloads`. Les *arr montent eux aussi `/data` et recréent
`/movies`, `/tv`, `/music` et `/downloads` en symlinks : les chemins
historiques restent valides et pointent vers les mêmes fichiers.

**Settings > Import from other apps** : ajouter Sonarr, Radarr, Lidarr,
Prowlarr et qBittorrent avec leur URL interne et leur API key. HolyArrs lit
les anciennes apps et ne les modifie pas ; il crée sa propre catégorie
`holyarrs` dans qBittorrent.

Les root folders des *arr sont maintenant `/data/movies`, `/data/tv` et
`/data/music`, comme HolyArrs : aucune path rule n'est nécessaire pour les
bibliothèques. Côté qBittorrent, ajouter le path pair
`/downloads` → `/data/downloads` dans **Settings > Downloaders** : sans lui,
HolyArrs ne retrouve pas les fichiers terminés. Si une ancienne app expose
encore `/movies`, `/tv` ou `/music`, ajouter la path rule correspondante.

Si un dossier `/movies` a déjà été ajouté, **Settings > Library folders >
Change path** vers `/data/movies` : les fichiers sont déjà au bon endroit,
rien n'est déplacé. Faire de même pour `/tv` et `/music`.

### Hardlinks

Le montage unique permet les hardlinks : `/data/downloads` et
`/data/movies` sont sur le même filesystem. Un torrent importé prend
**aucun espace supplémentaire** et qBittorrent continue de seeder. Un import
Usenet est déplacé. Vérifier dans **Settings > Library folders** que l'état
est « Instant, no extra space » ; sinon, le path pair qBittorrent manque ou
la NFS ne permet pas les liens (testé OK sur ce partage).

Les intégrations pointent vers des adresses privées (`10.244.x.x`). Activer
l'accès au réseau local dans **Settings > This app** (ou le switch équivalent
du premier démarrage) pour que HolyArrs puisse joindre Prowlarr, qBittorrent,
Plex et les *arr. Le même réglage est nécessaire pour un fournisseur OIDC
Pocket-ID résolu en `192.168.1.4`.

## Backups

- **Settings > Backups** : sauvegarde quotidienne par défaut (7 jours + 4
  hebdomadaires), plus un backup avant chaque mise à jour.
- **Télécharger le key kit** (Settings > Backups > Master key) et le garder
  hors du cluster. Les backups ne contiennent jamais la clé maîtresse.
- Télécharger aussi un backup hors du cluster : le PVC Longhorn protège
  contre la perte d'un nœud, pas contre une erreur de manipulation.
- Restauration : **Settings > Backups > Restore from a file**, avec le key
  kit correspondant.

## Metadata et vie privée

- Par défaut, les métadonnées passent par `api.holyarrs.com` (serveur de
  l'auteur). Le mode se change dans **Settings > Metadata** : serveur
  HolyArrs, clés personnelles (TMDB, etc.) ou `Off`.
- Le contrôle de mise à jour interne est coupé
  (`HOLYARRS_UPDATE_CHECK=off`) : les mises à jour passent par Renovate et
  GitOps.
- Les posters et trailers sont chargés par le navigateur depuis les domaines
  externes documentés par HolyArrs.

## Sécurité et ressources

- UID/GID `65534`, rootfs read-only, `/tmp` en `emptyDir`, capabilities
  `drop: [ALL]`, seccomp `RuntimeDefault`.
- Premier composant `media` avec une `CiliumNetworkPolicy` : ingress Traefik
  + kubelet + pods `media` ; egress DNS, `media`, et ports 80/443/25/465/587
  vers l'extérieur.
- PVC config `holyarrs-pvc` : 10 Gi Longhorn. Médias : `media-pvc` NFS 9 Ti
  RWX.
- Image `holyarrs/holyarrs`, tag épinglé et suivi par Renovate (manager
  Kubernetes).
- L'image est `FROM scratch` : pas de shell. Utiliser
  `kubectl -n media logs deploy/holyarrs` et `kubectl debug` pour
  diagnostiquer.

## Mise à jour

- Renovate ouvre une PR sur le tag de l'image. Merge puis sync de l'app
  `media`.
- Les migrations SQLite tournent au démarrage ; `/readyz` reste 503 pendant
  la migration, `/ping` reste 200.
- En cas de problème : restaurer le backup et le key kit, ou revenir à
  l'image précédente.

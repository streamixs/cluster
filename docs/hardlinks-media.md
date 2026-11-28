# Hardlinks et permissions des médias

Ce document décrit le montage NFS et le modèle de permissions communs aux
applications du namespace `media`.

## Un seul montage NFS

`media-pvc` est un export NFS (`192.168.1.10:/mnt/data/media`). Deux `subPath`
distincts (`/movies` et `/downloads`, par exemple) sont deux montages
différents du même export : `link()` renvoie `EXDEV` et l'import **copie** le
fichier au lieu de créer un hardlink.

Le pattern est donc :

1. monter `media-pvc` **une seule fois** sur `/data` ;
2. recréer les chemins attendus par l'application en symlinks avant
   `exec /init` ;
3. garder les chemins internes et les root folders inchangés.

Exemple pour Radarr :

```yaml
command: ["/bin/sh", "-c"]
args:
  - ln -sfn /data/movies /movies; ln -sfn /data/downloads /downloads; exec /init
volumeMounts:
  - name: media
    mountPath: /data
```

| Application | Chemins recréés |
|---|---|
| Radarr | `/movies` → `/data/movies`, `/downloads` → `/data/downloads` |
| Sonarr | `/tv` → `/data/tv`, `/downloads` → `/data/downloads` |
| Lidarr | `/music` → `/data/music`, `/downloads` → `/data/downloads` |
| HolyArrs | montage direct de `/data`, sans symlink |

Plex ne crée pas de hardlink : il peut conserver ses `subPath` en lecture
seule (`/movies`, `/tv`, `/music`).

## Permissions

Cible commune :

| Élément | Valeur |
|---|---|
| UID/GID des fichiers et dossiers | `65534:65534` |
| Dossiers | `755` |
| Fichiers | `644` |
| `fsGroup` des pods *arr | `3002` (groupe des dossiers NFS) |
| Plex | `PLEX_UID=65534`, `PLEX_GID=65534` |

Les fichiers hardlinkés partagent le même inode : leur mode est donc commun
aux deux chemins. Un fichier importé par Radarr peut être en `644` à la fois
côté `/downloads` et côté `/movies`.

qBittorrent peut créer de nouveaux fichiers en `700`. Radarr, Sonarr et
Lidarr les passent en `644` à l'import (`setPermissionsLinux`,
`chmodFolder=755`). Tant qu'ils ne sont pas importés, ces fichiers restent
lisibles par qBittorrent et les *arr, qui tournent tous en `65534`.

Le superviseur `s6` des images linuxserver et Plex tourne en root. Les
processus applicatifs (`radarr`, `sonarr`, `lidarr`, `qbittorrent-nox`,
`Plex Media Server`) tournent en `65534`. Ce root de supervision est
nécessaire au fonctionnement des images.

## Vérifier un hardlink

Même inode et `link=2` pour les deux chemins :

```bash
kubectl -n media exec deploy/radarr -c radarr -- \
  s6-setuidgid abc stat -c '%a %u:%g %h %i %n' \
  "/movies/.../film.mkv" "/downloads/.../film.mkv"
```

Tester `link()` sans toucher aux médias :

```bash
kubectl -n media exec deploy/radarr -c radarr -- s6-setuidgid abc sh -c \
  'd=/downloads/.link-test; f=/movies/.link-test; \
   echo x > "$d" && ln "$d" "$f" && stat -c "%h %i" "$d" "$f"; \
   rm -f "$d" "$f"'
```

Vérifier que Plex lit un fichier importé :

```bash
kubectl -n media exec deploy/plex -c plex -- \
  s6-setuidgid plex head -c 4 "/movies/.../film.mkv" >/dev/null && echo OK
```

## Ajouter une application

1. monter `media-pvc` une seule fois sur `/data` ;
2. créer les symlinks attendus avant `exec /init` ;
3. utiliser `PUID/PGID=65534` et `fsGroup: 3002` ;
4. ne pas remonter `/data/downloads` et la bibliothèque en `subPath` séparés ;
5. vérifier `link=2` sur un import réel.

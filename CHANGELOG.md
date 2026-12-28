# Changelog

## [0.12.1](https://github.com/streamixs/cluster/compare/v0.12.0...v0.12.1) (2026-12-28)


### Bug Fixes

* **deps:** update rclone/rclone docker tag to v1.76.1 ([#283](https://github.com/streamixs/cluster/issues/283)) ([cf5ae43](https://github.com/streamixs/cluster/commit/cf5ae4383a54949948a12ae05f99df6c28070c5f))
* **monitoring:** raccourcir les alertes Telegram trop longues ([#385](https://github.com/streamixs/cluster/issues/385)) ([03dd7a8](https://github.com/streamixs/cluster/commit/03dd7a812b60ca05f090f177bbde624b5b35cb55))

## [0.12.0](https://github.com/streamixs/cluster/compare/v0.11.0...v0.12.0) (2026-12-22)


### Features

* **backup:** copie hors site chiffrée des backups et des photos ([#378](https://github.com/streamixs/cluster/issues/378)) ([e66b08a](https://github.com/streamixs/cluster/commit/e66b08ae128d5384b1841e932588147f1c06753c))
* **hermes:** passer à v1.0.8 et suivre le nouveau versioning SemVer ([#366](https://github.com/streamixs/cluster/issues/366)) ([65e78af](https://github.com/streamixs/cluster/commit/65e78afa7bb6a957d3ff7f0746a970f9de922742))
* **immich:** passer à la v4.0.1 ([#377](https://github.com/streamixs/cluster/issues/377)) ([4940c8a](https://github.com/streamixs/cluster/commit/4940c8a7d19c2fb80aa7d58118232bdc491d76e7))
* **media:** deployer Cmdarr pour la decouverte Last.fm ([#341](https://github.com/streamixs/cluster/issues/341)) ([03caeac](https://github.com/streamixs/cluster/commit/03caeac3cb5ecdcee1df153cb2ca7c20fa09571d))


### Bug Fixes

* appliquer les corrections rapides de la revue du lab ([#369](https://github.com/streamixs/cluster/issues/369)) ([44d83c2](https://github.com/streamixs/cluster/commit/44d83c209c4210a3ffe2a794a6f69ab4ff3854a1))
* **backup:** passer la copie hors site sur l'API native de B2 ([#379](https://github.com/streamixs/cluster/issues/379)) ([c1e7dc0](https://github.com/streamixs/cluster/commit/c1e7dc0fb63604c9c24baaa0eeb6376057194c6a))
* **cert-manager:** remplacer Quad9 par Google DNS pour la propagation DNS-01 ([#360](https://github.com/streamixs/cluster/issues/360)) ([14f4df9](https://github.com/streamixs/cluster/commit/14f4df9310dd3724de066959f0e5b31469c3ed81))
* **hermes:** rendre /opt/data propriété de l'UID 10000 ([#367](https://github.com/streamixs/cluster/issues/367)) ([88e1f16](https://github.com/streamixs/cluster/commit/88e1f1621e24037be55d943da410a9766abf3e4e))
* **hermes:** transcrire les vocaux Telegram en français ([#368](https://github.com/streamixs/cluster/issues/368)) ([b43e38b](https://github.com/streamixs/cluster/commit/b43e38b1179fae21f18016ff578ed6e83fcc1758))
* **longhorn:** passer au chart 1.10.5 (palier 3/6) ([#375](https://github.com/streamixs/cluster/issues/375)) ([09ddf9c](https://github.com/streamixs/cluster/commit/09ddf9c83433697dad6bb868096fc52bd8686424))
* **longhorn:** passer au chart 1.8.2 (palier 1/6) ([#371](https://github.com/streamixs/cluster/issues/371)) ([8848e9d](https://github.com/streamixs/cluster/commit/8848e9d97669d1688aae0ea6cf5575dea10d07ef))
* **longhorn:** passer au chart 1.9.2 (palier 2/6) ([#374](https://github.com/streamixs/cluster/issues/374)) ([4fbdde7](https://github.com/streamixs/cluster/commit/4fbdde7b8afef7dc7dce194cef4a48ff318fa578))
* **media:** monter la bibliotheque musique dans Cmdarr ([#344](https://github.com/streamixs/cluster/issues/344)) ([0e88c21](https://github.com/streamixs/cluster/commit/0e88c211cfc6dbc25bd143ebd6eb110e34f79b89))
* **monitoring:** corriger l'OOM de Cmdarr et filtrer les alertes info ([#348](https://github.com/streamixs/cluster/issues/348)) ([c088407](https://github.com/streamixs/cluster/commit/c088407fa96cd9dfc9ca397c9558163e0501b361))
* **monitoring:** ne plus notifier PrometheusMissingRuleEvaluations ([#349](https://github.com/streamixs/cluster/issues/349)) ([fc73cb3](https://github.com/streamixs/cluster/commit/fc73cb34d63d44ca57056f75a6372afdc2611964))
* **scripts:** backup-configs-local compatible avec le bash 3.2 de macOS ([#372](https://github.com/streamixs/cluster/issues/372)) ([32350c9](https://github.com/streamixs/cluster/commit/32350c9d9fd2f3d1c387c52770d7bcecc31a7814))
* **scripts:** repli Python dans backup-configs-local pour les images sans tar ([#373](https://github.com/streamixs/cluster/issues/373)) ([c8b6685](https://github.com/streamixs/cluster/commit/c8b6685988e8a0e8bc6464a4a92be2d752cee5dd))

## [0.11.0](https://github.com/streamixs/cluster/compare/v0.10.0...v0.11.0) (2026-12-05)


### Features

* **netbox:** activer OIDC Pocket-ID et l ingression ([#307](https://github.com/streamixs/cluster/issues/307)) ([da3bffc](https://github.com/streamixs/cluster/commit/da3bffc1b4e4fcad38f1541f6192d5e168cc499c))
* **netbox:** ajouter le plugin netbox-kea-ng ([#316](https://github.com/streamixs/cluster/issues/316)) ([812b4e7](https://github.com/streamixs/cluster/commit/812b4e7c56ab9b36d9fbdd2211384810fd8460c9))
* **netbox:** ajouter le socle IPAM/CMDB ([#302](https://github.com/streamixs/cluster/issues/302)) ([b919211](https://github.com/streamixs/cluster/commit/b919211e516b5f974b348e6bab101358eb228210))
* **netbox:** ajouter le sync Proxmox/Kubernetes/TrueNAS ([#309](https://github.com/streamixs/cluster/issues/309)) ([162f5a0](https://github.com/streamixs/cluster/commit/162f5a0ff9134d1cb9e6bf8b52296ed8d1f216c5))
* **platform:** affecter les classes apps, media et batch ([#333](https://github.com/streamixs/cluster/issues/333)) ([1c1d64d](https://github.com/streamixs/cluster/commit/1c1d64d6df120e81edb794cc54d2c096c45f1f4b))
* **platform:** assigner platform-critical aux composants critiques ([#332](https://github.com/streamixs/cluster/issues/332)) ([8373b22](https://github.com/streamixs/cluster/commit/8373b226e7c28c0f2df31cb5b5d7d2f3c4d3c086))
* **platform:** PriorityClass et PDB critiques ([#331](https://github.com/streamixs/cluster/issues/331)) ([923d121](https://github.com/streamixs/cluster/commit/923d12165dc79d06bcab5fc8072280332993c3df))
* **resources:** garde-fous de ressources Phase 1 ([#322](https://github.com/streamixs/cluster/issues/322)) ([a091094](https://github.com/streamixs/cluster/commit/a0910946ca5d19a477c3f2429978c6efc516eac3))
* **resources:** right-sizing de la stack media ([#328](https://github.com/streamixs/cluster/issues/328)) ([858d71a](https://github.com/streamixs/cluster/commit/858d71a020c53e1fd5e5a68fb02a481d48a6ec6a))
* **resources:** right-sizing NetBox, monitoring et Hermes ([#329](https://github.com/streamixs/cluster/issues/329)) ([f44db4c](https://github.com/streamixs/cluster/commit/f44db4c9c1df5c454a1c7c36b945b0543b57de90))


### Bug Fixes

* **monitoring:** arrêter les notifications Watchdog dans Telegram ([#324](https://github.com/streamixs/cluster/issues/324)) ([47758de](https://github.com/streamixs/cluster/commit/47758de2db8ed4d7a9a8b8500f27aabfe493f8d0))
* **netbox:** autoriser le host du sync ([#310](https://github.com/streamixs/cluster/issues/310)) ([3903727](https://github.com/streamixs/cluster/commit/390372777b9a5d6a5761a30250358c1fa8bb3a97))
* **netbox:** autoriser le worker a joindre l API Kubernetes ([#304](https://github.com/streamixs/cluster/issues/304)) ([d1aefef](https://github.com/streamixs/cluster/commit/d1aefef0c74310b5f2a214a91ebea47881502050))
* **netbox:** autoriser Prometheus à scraper les métriques ([#323](https://github.com/streamixs/cluster/issues/323)) ([5b0aa4d](https://github.com/streamixs/cluster/commit/5b0aa4d4d5fe1984b5ff99aeb7ed6cb50b707251))
* **netbox:** colocaliser web et worker sur les PVC RWO ([#317](https://github.com/streamixs/cluster/issues/317)) ([4b999b9](https://github.com/streamixs/cluster/commit/4b999b9fdb2c87cb26984c27b302a8df224eeedd))
* **netbox:** importer TrueNAS via JSON-RPC en lecture seule ([#315](https://github.com/streamixs/cluster/issues/315)) ([63350e3](https://github.com/streamixs/cluster/commit/63350e3f96f22ba73814f1c3f0159f68eb5fd829))
* **netbox:** ne pas ecraser le DNS de la VIP Traefik ([#313](https://github.com/streamixs/cluster/issues/313)) ([e4585a5](https://github.com/streamixs/cluster/commit/e4585a5614e02531e3f1cf4c9af9d2268685b9a3))
* **netbox:** ne pas reecrire la description de la VIP ([#314](https://github.com/streamixs/cluster/issues/314)) ([fee1c34](https://github.com/streamixs/cluster/commit/fee1c34cb52d57124366f297d1c188092c602aa8))
* **netbox:** supporter les longues migrations initiales ([#305](https://github.com/streamixs/cluster/issues/305)) ([b259a79](https://github.com/streamixs/cluster/commit/b259a79826a634a2d800cc6bcbb28d6e665ac63c))
* **netbox:** utiliser les IDs de tags dans le sync ([#311](https://github.com/streamixs/cluster/issues/311)) ([bfacf25](https://github.com/streamixs/cluster/commit/bfacf25b8877fb12e88404bc8ecf938326c091e0))
* **netbox:** utiliser parent_object_type pour les services ([#312](https://github.com/streamixs/cluster/issues/312)) ([2cc23ec](https://github.com/streamixs/cluster/commit/2cc23ecfbaaf5c004148d62d9d3600ec25c64a93))
* **plex:** baisser les limites après confirmation du transcodage matériel ([#330](https://github.com/streamixs/cluster/issues/330)) ([0494d13](https://github.com/streamixs/cluster/commit/0494d13634f625a0d0b55617a2fce4f69d619b04))
* **resources:** relever les limites CPU des contrôleurs ([#326](https://github.com/streamixs/cluster/issues/326)) ([e0d9366](https://github.com/streamixs/cluster/commit/e0d93660fa8f505c847a5b12f4f2b7c3bc374ef0))
* **resources:** respecter le minimum du LimitRange ([#325](https://github.com/streamixs/cluster/issues/325)) ([2e492e0](https://github.com/streamixs/cluster/commit/2e492e00fba469501e337f963603e681c589d8a5))
* **securo:** démarrer Redis sans le RDB incompatible ([#327](https://github.com/streamixs/cluster/issues/327)) ([e83a256](https://github.com/streamixs/cluster/commit/e83a256631302a84984514df02ece0849120eaf9))
* **talos:** drain manuel par defaut avant upgrade ([#338](https://github.com/streamixs/cluster/issues/338)) ([e82b610](https://github.com/streamixs/cluster/commit/e82b610c6eec7ab3531baf0f7e987a996aa82ec0))
* **talos:** fiabiliser la procedure d'upgrade et passer en v1.12.12 ([#337](https://github.com/streamixs/cluster/issues/337)) ([7ea2c9e](https://github.com/streamixs/cluster/commit/7ea2c9e953aa1b26ff1917a637bcd8e2e330d736))
* **traefik:** preserver l IP cliente avec externalTrafficPolicy Local ([#306](https://github.com/streamixs/cluster/issues/306)) ([f91334f](https://github.com/streamixs/cluster/commit/f91334f264d1b3c2eed909f2986d4b4e8f5db9dd))

## [0.10.0](https://github.com/streamixs/cluster/compare/v0.9.0...v0.10.0) (2026-12-02)


### Features

* **backup:** automatiser les backups critiques ([#281](https://github.com/streamixs/cluster/issues/281)) ([da51452](https://github.com/streamixs/cluster/commit/da5145280e86bc50c8cab9f86093be8d2d4565d9))
* **crowdsec:** ajouter la web UI ([#290](https://github.com/streamixs/cluster/issues/290)) ([ec207ce](https://github.com/streamixs/cluster/commit/ec207ceb76420b230ad03e61d9ab2e48dd19cd07))
* **crowdsec:** appliquer le bouncer a tous les domaines ([#275](https://github.com/streamixs/cluster/issues/275)) ([ec544e1](https://github.com/streamixs/cluster/commit/ec544e13db198aa9e193a46a052632c997721791))
* **crowdsec:** attacher le bouncer a HolyArrs en canary ([#274](https://github.com/streamixs/cluster/issues/274)) ([dbd6186](https://github.com/streamixs/cluster/commit/dbd61862a073c9df4e9b0e75aebc6a07beceba57))
* **crowdsec:** deployer le moteur avec CNPG et blocklists ([#269](https://github.com/streamixs/cluster/issues/269)) ([e7b9eca](https://github.com/streamixs/cluster/commit/e7b9eca10c93520590692585f7fb1b800c638369))
* **crowdsec:** installer le bouncer Traefik ([#273](https://github.com/streamixs/cluster/issues/273)) ([384c2be](https://github.com/streamixs/cluster/commit/384c2beacc1cbd1dc3381f2c9314597e4e34a0fa))
* **goldilocks:** ajouter les recommandations VPA ([#293](https://github.com/streamixs/cluster/issues/293)) ([2860f3f](https://github.com/streamixs/cluster/commit/2860f3f49a8c95f4b660ec09a798dc3dfa0b9479))
* **media:** ajouter HolyArrs ([#262](https://github.com/streamixs/cluster/issues/262)) ([7c0ac3f](https://github.com/streamixs/cluster/commit/7c0ac3f4a412c8e39fce4d3ad8b049e6f15f1390))
* **media:** separer Plex et les qBittorrent par noeud ([#297](https://github.com/streamixs/cluster/issues/297)) ([95eb24f](https://github.com/streamixs/cluster/commit/95eb24fa3caea536719c715656f83c31a0b393cd))
* **metrics:** ajouter metrics-server ([#292](https://github.com/streamixs/cluster/issues/292)) ([d1dcbf5](https://github.com/streamixs/cluster/commit/d1dcbf5a6692366daf5b6a5027617d90dbb803c3))
* **trivy:** ajouter le scan de vulnerabilites ([#295](https://github.com/streamixs/cluster/issues/295)) ([41f1cb7](https://github.com/streamixs/cluster/commit/41f1cb7635d048f1dfc41ed4917a9b2549b3d2d5))


### Bug Fixes

* **argocd:** autoriser les depots Helm metrics-server et goldilocks ([#294](https://github.com/streamixs/cluster/issues/294)) ([7172fe2](https://github.com/streamixs/cluster/commit/7172fe212d516a9a7374cb409e34dddb2a8a4437))
* **argocd:** ignorer le status des volumeClaimTemplates ([#257](https://github.com/streamixs/cluster/issues/257)) ([6a9b59d](https://github.com/streamixs/cluster/commit/6a9b59d45b0fe44e122fc7f8a3eae57d27991847))
* **argocd:** ignorer les champs defaultes des volumeClaimTemplates ([#258](https://github.com/streamixs/cluster/issues/258)) ([975b7c6](https://github.com/streamixs/cluster/commit/975b7c6f9eba776df47535cd758328a16ec6792e))
* **argocd:** preserver les certificats TLS de Cilium ([#259](https://github.com/streamixs/cluster/issues/259)) ([e4604a6](https://github.com/streamixs/cluster/commit/e4604a662413e4d5db94efde42cd86ec31e56367))
* **cilium:** rollout un noeud a la fois ([#260](https://github.com/streamixs/cluster/issues/260)) ([b3b629d](https://github.com/streamixs/cluster/commit/b3b629d62c9d171f1ccd54e08b743b8372469a23))
* **cilium:** sortir les certificats TLS du sync ArgoCD ([#261](https://github.com/streamixs/cluster/issues/261)) ([bd91149](https://github.com/streamixs/cluster/commit/bd911495d49b613d723d6b9c69629651c25efbb6))
* **cnpg:** autoriser l'instance manager entre les replicas ([#289](https://github.com/streamixs/cluster/issues/289)) ([063e1c0](https://github.com/streamixs/cluster/commit/063e1c020e05bad7d557fcd2398da05b071f0b2d))
* **crowdsec:** borner le nc de l'init container agent ([#272](https://github.com/streamixs/cluster/issues/272)) ([4527e53](https://github.com/streamixs/cluster/commit/4527e53cb67c5d6c3f7f7de0e0ff1c7c4899c678))
* **crowdsec:** corriger l'agent et activer l'enrolement ([#271](https://github.com/streamixs/cluster/issues/271)) ([6329de7](https://github.com/streamixs/cluster/commit/6329de7cdd5d8609c27fa881b110860276158a1c))
* **crowdsec:** epingler le secret LAPI via SOPS ([#291](https://github.com/streamixs/cluster/issues/291)) ([d7b3eb1](https://github.com/streamixs/cluster/commit/d7b3eb1dc892a5dcdf5164e5021309d97b37467b))
* **crowdsec:** whitelister l IP publique de la maison ([#300](https://github.com/streamixs/cluster/issues/300)) ([a15bc56](https://github.com/streamixs/cluster/commit/a15bc565d6fbc085ac9e3e1a11fd815b24762b67))
* **holyarrs:** eviter le conflit HOLYARRS_PORT ([#263](https://github.com/streamixs/cluster/issues/263)) ([0d210e2](https://github.com/streamixs/cluster/commit/0d210e2db6168b30aac420fd8b0da2f488cf7daf))
* **holyarrs:** un seul montage NFS pour les hardlinks ([#264](https://github.com/streamixs/cluster/issues/264)) ([e26b573](https://github.com/streamixs/cluster/commit/e26b5739d13987fd9aa4cdfe840133a02351e659))
* **longhorn:** renseigner spec.name du RecurringJob ([#284](https://github.com/streamixs/cluster/issues/284)) ([1b96d02](https://github.com/streamixs/cluster/commit/1b96d02463060e35afe92ccae48cda00591c6786))
* **monitoring:** alerter sur l'etat des backups Longhorn ([#285](https://github.com/streamixs/cluster/issues/285)) ([082f462](https://github.com/streamixs/cluster/commit/082f462cc8f1187a4aefd12f4e92f9b45daeee7e))
* **plex:** aligner Plex sur l'UID/GID 65534 ([#266](https://github.com/streamixs/cluster/issues/266)) ([34722be](https://github.com/streamixs/cluster/commit/34722be7a9105a14b3ac0de2385082cd98c01273))
* **plex:** utiliser un tag d image existant ([#298](https://github.com/streamixs/cluster/issues/298)) ([8e50833](https://github.com/streamixs/cluster/commit/8e50833e3510618090fa341ea61d74b9c87f1184))
* **radarr:** monter la NFS une seule fois pour les hardlinks ([#265](https://github.com/streamixs/cluster/issues/265)) ([6b552ff](https://github.com/streamixs/cluster/commit/6b552ff91dc1967418279a8b733712dd66df3403))
* **securo:** adapter les overrides DB au chart 0.23.0 ([#254](https://github.com/streamixs/cluster/issues/254)) ([1d61111](https://github.com/streamixs/cluster/commit/1d6111118f4310698c878a1e78d63914da303c4f))
* **securo:** autoriser la base a joindre MinIO ([#286](https://github.com/streamixs/cluster/issues/286)) ([dc0db9d](https://github.com/streamixs/cluster/commit/dc0db9d22dc1b628dd29e454419c7f30efd1e2f2))
* **securo:** supprimer le pod de test du chart 0.23.0 ([#256](https://github.com/streamixs/cluster/issues/256)) ([9270aa6](https://github.com/streamixs/cluster/commit/9270aa6528caaa2c732594c6910630f270a78a74))
* **sonarr,lidarr:** monter la NFS une seule fois pour les hardlinks ([#267](https://github.com/streamixs/cluster/issues/267)) ([7687e4c](https://github.com/streamixs/cluster/commit/7687e4c489d32f2d61a938653f45c3714f6a3e91))
* **trivy:** accelerer le scan initial ([#296](https://github.com/streamixs/cluster/issues/296)) ([a6eaba8](https://github.com/streamixs/cluster/commit/a6eaba84a16abcec533479a5430def8a7ea246ac))

## [0.9.0](https://github.com/streamixs/cluster/compare/v0.8.0...v0.9.0) (2026-11-28)


### Features

* **argocd:** add Pocket-ID OIDC and RBAC ([#239](https://github.com/streamixs/cluster/issues/239)) ([4c48a91](https://github.com/streamixs/cluster/commit/4c48a913a39a92475b41e96ada3832d8c4cd8860))
* **argocd:** restrict platform AppProject scope ([#238](https://github.com/streamixs/cluster/issues/238)) ([380d24b](https://github.com/streamixs/cluster/commit/380d24b3b6c8a1a1946ee55b4f16b5b53cf2ad95))
* **monitoring:** add actionable alert rules ([#245](https://github.com/streamixs/cluster/issues/245)) ([8408dec](https://github.com/streamixs/cluster/commit/8408deca22b3e2e1f75d6d5f599dd340555bbcaf))
* **monitoring:** add ArgoCD sync and health alerts ([#250](https://github.com/streamixs/cluster/issues/250)) ([4d9bad7](https://github.com/streamixs/cluster/commit/4d9bad702570c8eb4ec684d2eee8983a4386374a))
* **monitoring:** enable Telegram alerting and secure Grafana admin ([#234](https://github.com/streamixs/cluster/issues/234)) ([9114367](https://github.com/streamixs/cluster/commit/91143675f1164932b1ac55c17b4f6155eeaebd79))
* **monitoring:** scrape cert-manager, Longhorn and CNPG ([#242](https://github.com/streamixs/cluster/issues/242)) ([692d3d5](https://github.com/streamixs/cluster/commit/692d3d52c18ccf177837525873965f874705b82c))
* **network:** isolate argocd/auth and enforce PSS ([#247](https://github.com/streamixs/cluster/issues/247)) ([72ed42a](https://github.com/streamixs/cluster/commit/72ed42ae38239c0459478264dadca49f544902cb))


### Bug Fixes

* **argocd:** unblock monitoring manifest generation ([#249](https://github.com/streamixs/cluster/issues/249)) ([c417b91](https://github.com/streamixs/cluster/commit/c417b91dd0055b9398dd6ca7939a3c4011fe4177))
* **auth:** use 32-char oauth2-proxy cookie secret ([#226](https://github.com/streamixs/cluster/issues/226)) ([0e0934c](https://github.com/streamixs/cluster/commit/0e0934cf460e50b8cb2b0c2c5c62ccfadc3fa2a2))
* **auth:** use oauth2-proxy root endpoint for forward-auth ([#227](https://github.com/streamixs/cluster/issues/227)) ([d57e719](https://github.com/streamixs/cluster/commit/d57e71969abb6cc980649a55675e77d1127cf379))
* **auth:** use plural cookie domains for oauth2-proxy ([#228](https://github.com/streamixs/cluster/issues/228)) ([46822b4](https://github.com/streamixs/cluster/commit/46822b44370fd1f0055e6583a2dd89ce3e26ee92))
* **ci:** retry and checksum-verify CI tool downloads ([#217](https://github.com/streamixs/cluster/issues/217)) ([7c467b9](https://github.com/streamixs/cluster/commit/7c467b9ec3a4ee26d6d14b3c824530c1b9a9f14c))
* **monitoring:** drop Grafana rollingUpdate for Recreate ([#236](https://github.com/streamixs/cluster/issues/236)) ([6e64057](https://github.com/streamixs/cluster/commit/6e64057bce0d2c682ee6197296d8fd8046dbfa41))
* **monitoring:** route InfoInhibitor to null ([#248](https://github.com/streamixs/cluster/issues/248)) ([4b85590](https://github.com/streamixs/cluster/commit/4b8559019b249c59f8dfc57eeb2ac65b315e7af1))
* **monitoring:** unblock Grafana rollout and use public alert URLs ([#235](https://github.com/streamixs/cluster/issues/235)) ([e0faec3](https://github.com/streamixs/cluster/commit/e0faec33cf279962c0532fc6b4930d1119c689a6))

## [0.8.0](https://github.com/streamixs/cluster/compare/v0.7.0...v0.8.0) (2026-10-21)


### Features

* **hermes:** improve hermes access ([#189](https://github.com/streamixs/cluster/issues/189)) ([411fd35](https://github.com/streamixs/cluster/commit/411fd35f3a75c9e637204a6ee047610f287d287d))
* **plex:** add igpu integration intel ([#194](https://github.com/streamixs/cluster/issues/194)) ([4f0faf6](https://github.com/streamixs/cluster/commit/4f0faf688d2a36b3c5be328158087421bd662810))


### Bug Fixes

* **docs:** corriger l'IP de TrueNAS (192.168.1.10) ([#186](https://github.com/streamixs/cluster/issues/186)) ([381fe40](https://github.com/streamixs/cluster/commit/381fe4011d763d44ddc8a6fb96b83f533d85a177))
* **loki:** remove gateway from loki and fix endpoint ([#191](https://github.com/streamixs/cluster/issues/191)) ([441a0b3](https://github.com/streamixs/cluster/commit/441a0b336121f061596e411fbce2348cdd8c1712))
* **traefik:** add policy for traefik ([#193](https://github.com/streamixs/cluster/issues/193)) ([29b3feb](https://github.com/streamixs/cluster/commit/29b3feb68a49707b99aa18d0778635a6bb06252d))
* **traefik:** add second instance and do not deploy on same worker and fix ip ([#192](https://github.com/streamixs/cluster/issues/192)) ([d4f65ef](https://github.com/streamixs/cluster/commit/d4f65efd7c3dfbe347d93e34e3afe39ad7506928))

## [0.7.0](https://github.com/streamixs/cluster/compare/v0.6.1...v0.7.0) (2026-09-22)


### Features

* **hermes:** deployer l'agent Hermes avec gateway Telegram ([#173](https://github.com/streamixs/cluster/issues/173)) ([4556555](https://github.com/streamixs/cluster/commit/45565555e4f0d4e8ede2a2019f2ec787b61afaad))
* **hermes:** exposer le dashboard sur hermes.streamixs.com via Pocket-ID ([#177](https://github.com/streamixs/cluster/issues/177)) ([87078be](https://github.com/streamixs/cluster/commit/87078bece5fe7a6d4992ccd8b1c749c3fac620da))
* **securo:** deployer Securo, gestionnaire de finances auto-heberge ([e477cde](https://github.com/streamixs/cluster/commit/e477cde2acfb198706319af1b11333aae69da1d9))
* **securo:** deployer Securo, gestionnaire de finances auto-heberge ([#154](https://github.com/streamixs/cluster/issues/154)) ([e477cde](https://github.com/streamixs/cluster/commit/e477cde2acfb198706319af1b11333aae69da1d9))


### Bug Fixes

* **argocd:** permettre de figer l'auto-sync de securo ([#158](https://github.com/streamixs/cluster/issues/158)) ([4409c48](https://github.com/streamixs/cluster/commit/4409c483f2cc8acdf1a5e7f80defc4622eeaed6b))
* **hermes:** activer le plugin telegram via un managed scope ([#174](https://github.com/streamixs/cluster/issues/174)) ([673e64d](https://github.com/streamixs/cluster/commit/673e64d60c4973bf08246b4afe5fd8fb21875626))
* **hermes:** declarer la VM Ollama comme provider custom ([#175](https://github.com/streamixs/cluster/issues/175)) ([ac671a4](https://github.com/streamixs/cluster/commit/ac671a47c0c8925815f6f40d4784f0800f08b395))
* **hermes:** une seule authentification sur le dashboard ([#178](https://github.com/streamixs/cluster/issues/178)) ([4116f20](https://github.com/streamixs/cluster/commit/4116f20e5d070a115d3c8e34d7fb04d4a582f241))

## [0.6.1](https://github.com/streamixs/cluster/compare/v0.6.0...v0.6.1) (2026-08-18)


### Bug Fixes

* **deps:** epingler argo-rollouts et couvrir les dependances non suivies ([#148](https://github.com/streamixs/cluster/issues/148)) ([36e2024](https://github.com/streamixs/cluster/commit/36e2024efcf49c478d6ddf4e9655dbf562c3a9e4))

## [0.6.0](https://github.com/streamixs/cluster/compare/v0.5.0...v0.6.0) (2026-08-18)


### Features

* **cilium:** palier 1 - passer de 1.17.1 a 1.18.12 ([#143](https://github.com/streamixs/cluster/issues/143)) ([a943585](https://github.com/streamixs/cluster/commit/a943585e916e326ceaa7c9d255c50423f033b73b))
* **cilium:** palier 2 - passer de 1.18.12 a 1.19.6 ([#146](https://github.com/streamixs/cluster/issues/146)) ([5277228](https://github.com/streamixs/cluster/commit/5277228504c21cdabad0ea7b785d26ab0f720e6b))
* **cilium:** palier 3 - passer de 1.19.6 a 1.20.1 ([#147](https://github.com/streamixs/cluster/issues/147)) ([7b32c8e](https://github.com/streamixs/cluster/commit/7b32c8e0735edf52a92da51eaceeebf1ad6f5532))

## [0.5.0](https://github.com/streamixs/cluster/compare/v0.4.0...v0.5.0) (2026-08-09)


### Features

* **media:** deployer autobrr pour l'automatisation des annonces IRC ([#137](https://github.com/streamixs/cluster/issues/137)) ([3937386](https://github.com/streamixs/cluster/commit/393738632ae858bf2acccb67f1ce9bccff04f4ce))


### Bug Fixes

* **media:** durcir la resilience de qbittorrent et qbittorrent-seed ([#134](https://github.com/streamixs/cluster/issues/134)) ([e6be0c4](https://github.com/streamixs/cluster/commit/e6be0c4f922cde40360f631863bfc862ebfa5156))

## [0.4.0](https://github.com/streamixs/cluster/compare/v0.3.1...v0.4.0) (2026-05-20)


### Features

* **ci:** kustomize build + kubeconform validation par app ([#102](https://github.com/streamixs/cluster/issues/102)) ([19e2b1e](https://github.com/streamixs/cluster/commit/19e2b1e052ef4ae418bc28e5cc2d95907571950b))

## [0.3.1](https://github.com/streamixs/cluster/compare/v0.3.0...v0.3.1) (2026-05-20)


### Bug Fixes

* **gitops:** back on version of traefik-forward-auth ([#100](https://github.com/streamixs/cluster/issues/100)) ([3097e2a](https://github.com/streamixs/cluster/commit/3097e2af536610327ba198bbce136bca2535a6c6))

## [0.3.0](https://github.com/streamixs/cluster/compare/v0.2.0...v0.3.0) (2026-05-19)


### Features

* **ci:** trunk-based workflow + release-please automation ([#98](https://github.com/streamixs/cluster/issues/98)) ([2fb142b](https://github.com/streamixs/cluster/commit/2fb142b03a86a4a6786a5b2c9c785d67a9d01b9a))

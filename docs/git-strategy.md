# Stratégie Git, Commit et Release de jeedom2ha

## Objectif

Ce document définit la politique Git unique de `jeedom2ha`.
Il s'applique aux mainteneurs du dépôt, aux contributeurs humains, aux agents IA BMAD, Codex, Claude Code et Antigravity, ainsi qu'aux automatisations de contribution et de release.

`jeedom2ha` est un plugin Jeedom avec daemon Python et logique de publication vers Home Assistant.
Le projet a une contrainte forte de fiabilité, de traçabilité et de gouvernance de release.
La politique Git doit donc être compatible avec un cycle de publication Jeedom Market en canaux `beta` et `stable`.

Ce document fait autorité.
Toute documentation, CI, automatisation ou pratique contradictoire doit être réalignée sur cette politique.

## Modèle canonique de branches

Le modèle canonique du projet est :

`story branch -> main -> beta -> stable`

Les rôles des branches sont figés :

- `main` est la branche d'intégration canonique.
- `beta` est la branche de release candidate et de publication Jeedom Market beta.
- `stable` est la branche de release de production et de publication Jeedom Market stable.
- `develop` n'est pas canonique et ne doit plus apparaître dans la gouvernance cible du projet.

Les automatisations de contribution, y compris Dependabot, doivent cibler `main` par défaut.
Une exception ne doit exister que si elle est explicitement justifiée et documentée.

## Protocole local obligatoire

- Le clone principal local sert de miroir propre de `origin/main`.
- Le clone principal local sert uniquement à la synchronisation, à la review et à la création des branches et worktrees de travail.
- Le clone principal local doit rester sur `main`, propre, sans développement actif.
- Aucun développement de story, de fix ou de sujet équivalent ne doit être réalisé dans le clone principal local.
- Toute story ou tout fix doit être réalisé dans une branche dédiée créée depuis `main`.
- Toute story ou tout fix doit être réalisé dans un worktree dédié attaché à cette branche dédiée.
- Une branche active ne doit porter qu'un seul sujet non validé.
- Un worktree actif ne doit porter qu'un seul sujet non validé.

## Préflight Git bloquant avant tout développement

- Avant tout travail de développement, l'agent ou le contributeur doit vérifier que la branche courante n'est pas une branche protégée.
- Avant tout travail de développement, l'agent ou le contributeur doit vérifier que le working tree est propre.
- Avant tout travail de développement, l'agent ou le contributeur doit vérifier que la branche courante est cohérente avec la story, le fix ou le sujet demandé.
- Avant tout travail de développement, l'agent ou le contributeur doit vérifier que la branche active ne contient pas déjà un autre sujet non validé.
- Si une vérification de préflight échoue, l'agent ou le contributeur doit s'arrêter et réaligner le contexte Git avant de poursuivre.

## Règles de création de branches

- Tout développement doit partir d'une branche courte créée depuis `main`.
- Toute branche de travail doit être utilisée depuis un worktree dédié.
- Une branche de travail doit porter un seul objectif livrable.
- Une branche de travail doit correspondre à une story, un fix ou un changement documentaire clairement identifié.
- Le nom de branche doit décrire explicitement l'objectif traité.
- Une branche de travail ne doit pas être créée depuis `beta`.
- Une branche de travail ne doit pas être créée depuis `stable`.
- `beta` ne doit avancer que depuis `main`.
- `stable` ne doit avancer que depuis `beta`.

## Règles de commit

- Tous les messages de commit doivent suivre Conventional Commits.
- Un commit doit représenter un changement logique cohérent.
- Un commit ne doit pas mélanger plusieurs objectifs sans lien direct.
- Le message de commit doit être lisible sans contexte implicite.
- Les commits intermédiaires sont autorisés uniquement sur une branche de travail.
- Un commit local ne constitue pas une publication.
- Tant qu'un changement n'est pas poussé sur la branche distante prévue, il n'est pas gouverné par le flux collaboratif du dépôt.

## Règles de push

- Un contributeur humain ou un agent IA doit pousser uniquement sa branche de travail.
- Un agent IA ne doit jamais pousser directement sur `main`.
- Un agent IA ne doit jamais pousser directement sur `beta`.
- Un agent IA ne doit jamais pousser directement sur `stable`.
- Un push direct sur une branche protégée ne doit pas être utilisé comme mode normal d'intégration.
- `beta` et `stable` ne doivent avancer que par un flux de promotion contrôlé.
- Un historique local en avance sur l'origine ne doit pas être confondu avec une intégration publiée.

## Règles de pull request

- Toute branche de travail doit ouvrir une pull request vers `main`.
- Une pull request doit avoir un seul objectif explicite.
- Une pull request doit identifier clairement la story ou le fix traité.
- Une pull request de développement ne doit jamais cibler `beta`.
- Une pull request de développement ne doit jamais cibler `stable`.
- La promotion de `main` vers `beta` doit passer par une pull request dédiée de promotion, ouverte depuis `main` ou depuis une branche `release/vX.Y.Z`.
- La promotion de `beta` vers `stable` doit passer par une pull request dédiée de promotion.
- Aucune pull request ne doit cibler `develop`.

## Règles de merge

- Le merge canonique d'une branche de travail vers `main` est le squash merge.
- Le squash merge vers `main` est la forme normale d'intégration des stories et des fixes.
- La promotion de `main` vers `beta` doit se faire par merge commit de promotion.
- La promotion de `beta` vers `stable` doit se faire par merge commit de promotion.
- Une promotion de release ne doit pas utiliser squash merge.
- Une promotion de release ne doit pas utiliser cherry-pick comme méthode normale.
- Une story ne doit jamais être mergée directement vers `beta`.
- Une story ne doit jamais être mergée directement vers `stable`.
- `stable` ne doit jamais être promue directement depuis `main`.
- La promotion vers `beta` transite par une branche `release/vX.Y.Z` contenant le paquet épuré (voir section dédiée ci-dessous) ; `stable` n'est promue que depuis `beta`. Le merge reste un merge commit.

## Politique de promotion `main -> beta -> stable`

- `beta` ne reçoit que des changements déjà intégrés sur `main`.
- `stable` ne reçoit que des changements déjà intégrés sur `beta`.
- `beta` est le canal de validation de release candidate du projet.
- `beta` est le canal de publication Jeedom Market beta.
- `stable` est le canal de publication de production du projet.
- `stable` est le canal de publication Jeedom Market stable.
- Une correction détectée en `beta` doit repartir sur une nouvelle branche de travail créée depuis `main`.
- Cette correction doit revenir dans `main` avant toute nouvelle promotion vers `beta`.
- Cette correction doit passer par `beta` avant toute promotion vers `stable`.
- `beta` et `stable` ne doivent pas recevoir de correctif direct hors de ce flux.

## Paquet Market épuré et branches `release/vX.Y.Z` (story A2, décision D2)

`beta` et `stable` ne reçoivent **jamais** l'arbre complet de `main` : elles reçoivent un
**paquet épuré** produit par `scripts/build-market-package.sh` à partir d'un SHA de `main`
déjà déployé et validé sur la box (SHA portant un tag `deploy-...`).

- Le manifeste d'exclusion est `.github/market-package/manifest.txt` (dérivé de
  `.rsync-plugin-deploy.filter`). Divergences : `CLAUDE.md`, `.gitignore` et `.rsync-plugin-deploy.filter` sont exclus ; `docs/fr_FR/` et `docs/en_US/` sont **inclus**, car
  `plugin_info/info.json` référence `docs/#language#/changelog*.md` et `docs/#language#/index.md`
  (`#language#` est remplacé par le cœur Jeedom).
- Le script écrit le paquet sur une branche `release/vX.Y.Z` créée depuis l'état courant de
  `beta`, en **un seul commit** : `release vX.Y.Z (source <sha>)`.
- La promotion se fait par PR `release/vX.Y.Z -> beta`, puis `beta -> stable`, fusionnées par
  **merge commit** : jamais fast-forward, jamais squash, jamais push direct.
- Le script ne pousse jamais lui-même ; push et PR sont des actions humaines explicites.
- Une story ne cible toujours jamais `beta`/`stable` : seules les branches `release/vX.Y.Z`
  produites par ce script ciblent `beta`, et seule `beta` cible `stable`.
- La CI (`Market Package Check`) rejette toute régression du manifeste.

### Décision retenue pour la protection de branche (Option 1)

`beta`/`stable` sont probablement protégées par des checks requis issus de
`.github/workflows/`. Or `.github/` est exclu du paquet. Deux options existaient :

- **Option 1 (retenue pour cette story)** : conserver sur `beta`/`stable` un sous-ensemble
  minimal de `.github/` — le seul workflow `market-package-check.yml` et les deux fichiers
  qu'il utilise (`.github/market-package/manifest.txt`, `market_package.py`), listés `retain`
  dans le manifeste. Le manifeste appliqué au **paquet livré** reste strict : ces fichiers ne
  sont ajoutés que sur la branche de release, pas dans le paquet plugin.
- **Option 2 (non retenue)** : ajuster les règles de protection de `beta`/`stable` pour
  n'exiger qu'un check propre aux releases.

**Statut : proposition documentaire.** Cette story ne modifie ni la configuration réelle de
protection de branche GitHub, ni les branches `beta`/`stable`. Points à traiter par Alex avant
la première promotion réelle :
1. **Traité** : `PR Routing Policy` (`pr-governance.yml`) autorise `main -> beta`,
   `release/vX.Y.Z -> beta` (format strict, sans suffixe) et `beta -> stable`, rien d'autre.
2. Les checks requis sur `beta`/`stable` doivent se limiter à `Market Package Check` (les autres
   workflows n'existent pas sur ces branches épurées).

## Règles spécifiques pour les agents IA multi-IDE

- L'outil utilisé ne change pas la politique Git du projet.
- Un agent IA doit considérer le clone principal local comme un miroir propre de `origin/main`, pas comme un espace de développement.
- Un agent IA doit se comporter comme un contributeur sur branche courte.
- Un agent IA doit travailler sur une branche dédiée à l'objectif courant.
- Un agent IA doit travailler dans un worktree dédié à l'objectif courant.
- Un agent IA ne doit pas réutiliser une branche active pour un autre objectif.
- Un agent IA ne doit pas prendre pour cible une branche contenant déjà un travail non validé sur un sujet distinct.
- Si plusieurs agents IA interviennent sur le même sujet, un humain doit désigner une branche de référence unique.
- Un agent IA peut créer des commits locaux de jalon sur sa branche de travail.
- Un agent IA ne doit jamais supposer qu'un commit local est visible sur GitHub.
- Un agent IA ne doit jamais auto-pousser vers `main`, `beta` ou `stable`.
- Si le contexte Git est incohérent avec l'objectif demandé, l'agent IA doit s'arrêter et demander un réalignement humain avant de poursuivre.

## Traitement du baseline historique pré-gouvernance

Le baseline historique pré-gouvernance du projet a été intégré et publié.
Il reste un repère historique, mais il ne constitue plus un régime d'exception actif.

Les règles applicables sont :

- Ce baseline doit être conservé comme repère d'intégration historique.
- Ce baseline ne doit pas être réécrit rétroactivement pour "faire propre".
- Ce baseline ne doit pas être rebasé, re-squashé ou re-découpé a posteriori comme politique de normalisation.
- La normalisation doit conserver un repère explicite de ce baseline historique.
- Toute nouvelle évolution doit suivre strictement la présente politique.

## Maintenance versions (exception gouvernée)

Une branche `maint/vX.Y` est une **exception au modèle canonique**.
Elle ne fait pas partie du flux normal `story branch → main → beta → stable`.

### Conditions de création

Une branche `maint/vX.Y` est créée :
- **Uniquement si un hotfix est nécessaire sur une version figée**.
- Jamais préventiment.
- Depuis le tag `vX.Y.0` correspondant, pas depuis `stable`.

### Règles applicables

- Nommage branche de maintenance : `maint/vX.Y` (ex. `maint/v1.1`)
- Nommage des branches de fix : `hotfix/vX.Y-nom-du-fix` créées depuis `maint/vX.Y`
- Nommage des tags de patch : `vX.Y.Z` (ex. `v1.1.1`)
- Protection GitHub : "Require PR before merging" obligatoire dès création
- Suppression : dès que la branche n'est plus utilisée après clôture du hotfix

### Forward-port obligatoire

Tout correctif appliqué sur `maint/vX.Y` **doit être forward-porté vers `main`**
via une branche `fix/vX.Y-nom-du-fix-port-to-main` créée depuis `main`, avec cherry-pick du commit de fix, et une PR squash standard vers `main`.

Le forward-port vers `main` fait partie de la **définition of done d'un hotfix**.
Un incident de maintenance n'est pas clos tant que ce forward-port n'est pas mergé sur `main`.

### Ce qui est interdit sur maint/vX.Y

- Créer une branche `maint/vX.Y` préventiment, sans hotfix réel à traiter.
- Utiliser `maint/vX.Y` comme base pour des stories ou des évolutions.
- Merger `maint/vX.Y` directement dans `main` — seul le cherry-pick ciblé est autorisé.
- Laisser une branche `maint/vX.Y` ouverte sans activité après clôture du hotfix.
- Oublier le forward-port vers `main` — l'incident reste ouvert jusqu'à son merge.

## Ce qui est interdit

- Développer une story ou un fix dans le clone principal local.
- Travailler directement sur `main` pour développer une story ou un fix.
- Travailler directement sur `beta` pour développer une story ou un fix.
- Travailler directement sur `stable` pour développer une story ou un fix.
- Utiliser le clone principal local comme worktree de développement.
- Utiliser un worktree actif pour plusieurs sujets non validés.
- Utiliser `develop` comme branche cible, branche d'intégration ou branche documentée.
- Merger une branche de travail directement dans `beta`.
- Merger une branche de travail directement dans `stable`.
- Promouvoir `stable` directement depuis `main`.
- Publier dans `beta` un changement qui n'est pas déjà passé par `main`.
- Publier dans `stable` un changement qui n'est pas déjà passé par `beta`.
- Corriger `beta` ou `stable` par un correctif direct hors du flux canonique.
- Utiliser le push direct comme mécanisme normal de release.
- Laisser Dependabot cibler une autre branche que `main` sans justification explicite.
- Réécrire rétroactivement le baseline historique pré-gouvernance déjà publié.

## Résumé opérationnel

1. Le clone principal local reste un miroir propre de `origin/main`.
2. Aucune story ni aucun fix n'est développé dans le clone principal local.
3. Toute évolution part d'une branche courte créée depuis `main` et utilisée dans un worktree dédié.
4. Une branche active porte un seul objectif livrable et aucun autre sujet non validé.
5. Le préflight Git est bloquant avant tout développement.
6. Tous les commits suivent Conventional Commits.
7. `main` est la seule branche d'intégration canonique.
8. Les branches de travail sont mergées vers `main` par squash merge.
9. `beta` ne reçoit que des changements déjà passés par `main`.
10. `stable` ne reçoit que des changements déjà passés par `beta`.
11. Toute correction détectée en `beta` repart sur une nouvelle branche depuis `main`.
12. Aucun agent IA ne pousse directement sur `main`, `beta` ou `stable`.

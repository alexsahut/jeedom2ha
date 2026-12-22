# Story 24.19 : Barrière en mode bascule : transmettre l'ordre comme Homebridge

Status: review

> Story de correction rédigée par clawcode le 2026-12-22 (`create-story`, BMAD 6.1), à partir de `origin/main` 895ab50, à la demande de ClaudeBox (go d'Alexandre du 21/12 à 23:57). Les décisions (a), (b) et (c) ont été validées par ClaudeBox le 21/12 à 23:59, avec trois précisions intégrées ci-dessous. Aucun nom réel, aucune IP (CC-48) : les constats ne citent que des identifiants. Le projet est gelé : seuls des défauts sont corrigés.

## Story

En tant qu'utilisateur dont un portail est piloté par une bascule Jeedom (`GB_TOGGLE`) et une logique Jeedom (scénario ou virtuel) qui décide du mouvement,
je veux que « Ouvrir » et « Fermer » dans Home Assistant transmettent la bascule même quand l'état est « arrêté » ou inconnu, comme le fait Homebridge,
afin de pouvoir piloter le portail depuis Home Assistant dans les mêmes cas que depuis l'app Maison, sans que le plugin bloque à la place de la logique Jeedom.

**Parcours : complet** (`docs/bmad-parcours-rapide-complet.md`) : le changement touche le démon et les ordres envoyés à un organe de sécurité.

## Constat de production (relevés en lecture seule de clawbox, 21/12, identifiants seulement)

- Équipement **496** (`virtual`, portail) : `GB_TOGGLE` **4542** (action), `BARRIER_STATE` **4543** (0 fermé, 252 en fermeture, 253 arrêté, 254 en ouverture, 255 ouvert), projeté en `cover.jeedom2ha_496`, mode `toggle_on_state`.
- 21/12 à 22:28:31 et 22:32:01 UTC : `[SYNC-CMD] eq_id=496 topic=jeedom2ha/496/set requested=CLOSE last_state=stopped raw_value=253 action=refuse_barrier_order`, `reason_code=barrier_stopped_direction_unknown`. Le portail était réellement grand ouvert ; l'état Jeedom valait 253 depuis 19:23.
- Tous les `SYNC-CMD` de cet équipement retrouvés dans le journal (02/12, 04/12 ×4, 07/12 ×3, 12/12, 19/12, 21/12 ×2) finissent en `refuse_barrier_order`.
- **Correction apportée par la lecture de 24-7** : des ordres HA ont abouti sur ce portail. Le 13/11 (preuve D7 de 24-7, en présence d'Alexandre), FERMER à 20:32:57 UTC et OUVRIR à 20:34:21 UTC sont passés par la bascule 4542 en `real_state_confirmation`, depuis les positions 255 puis 0. Les refus listés ci-dessus couvrent la fenêtre du journal (depuis le 02/12) ; leur motif reste à classer (Task 1).
- Côté HomeKit : Homebridge transmet l'appui à 4542 et c'est le **scénario Jeedom 112** qui décide (ouvrir, fermer, arrêter, reprendre selon le capteur et l'état mémorisé). Alexandre confirme que, depuis l'app Maison, un appui fonctionne quel que soit l'état.

### Pourquoi le plugin refuse aujourd'hui

`_BARRIER_TOGGLE_ALLOWED` (`resources/daemon/sync/command.py:98`, décision **D3 bis** de 24-7, ClaudeBox 01/11) : en mode bascule, `OPEN` n'est envoyé que depuis `closed` et `CLOSE` que depuis `open`. Depuis 253, le sens dépend d'une mémoire interne au scénario, invisible du plugin : on refusait par prudence. Résultat : HA est bloqué dans un cas que HomeKit traite.

### Date du passage de l'équipement 496 en `toggle_on_state`

Établie dans le dépôt : D3 bis (01/11) fait de la bascule le mode **toujours retenu** quand `GB_TOGGLE` et un état numérique existent, même avec `GB_OPEN` / `GB_CLOSE` (ignorés). Le portail était déjà dans ce cas à la Task 0 de 24-7 (`GB_OPEN` 4545, `GB_CLOSE` 4546, `GB_TOGGLE` 4542, `BARRIER_STATE` 4543). Il est donc en `toggle_on_state` depuis le déploiement de 24-7 (`53a6cda`, 02/11). La Task 1 le confirme sur l'export de production (`reason_details.barrier_mode`), sans autre recherche.

## Logique Jeedom de l'installation de référence (scénario 112, faits relevés par ClaudeBox)

Machine d'état pour moteur à impulsion unique (24-7, « Faits établis après la relecture de la PR #368 », et précision de ClaudeBox du 21/12) :

- fermé (0) → impulsion, le portail s'ouvre ;
- ouvert (255) → impulsion, écriture de 252, le portail se ferme ;
- en mouvement (252 ou 254) → impulsion = **arrêt**, le sens est mémorisé dans la variable Jeedom `stop` (par exemple `stop=fermeture`) ;
- arrêté (253) → repart selon le sens mémorisé ; **avec 253 et sans mémoire valable dans `stop`, le scénario n'envoie rien**.

Ce comportement est propre à cette installation. Le plugin n'en dépend pas : il transmet la bascule et laisse la logique Jeedom décider (règle de parité Homebridge). En particulier, une bascule pendant un mouvement peut arrêter ou inverser selon l'installation.

## Décisions (validées par ClaudeBox le 2026-12-21 à 23:59)

### D1 — Table état × ordre en mode bascule (`toggle_on_state`)

Le mode direct (`GB_OPEN` + `GB_CLOSE` sans bascule, `_BARRIER_DIRECT_ALLOWED`) **ne change pas**.

| État lu (relecture fraîche, I3) | OPEN | CLOSE |
|---|---|---|
| fermé (0) | transmis | refusé : `barrier_already_closed` |
| en fermeture (252) | transmis, la logique Jeedom décide (arrêt ou inversion selon l'installation) | refusé : `barrier_in_motion` (déjà en cours vers la position demandée) |
| arrêté (253) | transmis, WARNING (état incertain) | transmis, WARNING (état incertain) |
| en ouverture (254) | refusé : `barrier_in_motion` (déjà en cours vers la position demandée) | transmis, la logique Jeedom décide (arrêt ou inversion selon l'installation) |
| ouvert (255) | refusé : `barrier_already_open` | transmis |
| valeur hors table (`barrier_state` rend `None`) | transmis, WARNING (état incertain) | transmis, WARNING (état incertain) |
| relecture Jeedom en échec | refusé : `barrier_state_read_failed` (inchangé) | refusé : `barrier_state_read_failed` (inchangé) |

Règle : on ne refuse que lorsque la barrière est **déjà** à la position demandée, ou s'y rend déjà. Une bascule dans ces cas l'arrêterait ou l'inverserait (un toggle sur « ouvert » fermerait un portail auquel HA demande d'ouvrir). Les codes de refus restent ceux d'aujourd'hui, pour ne pas casser la lecture des journaux. Le code `barrier_stopped_direction_unknown` n'est plus produit par le mode bascule.

Les refus **en amont** de la table restent identiques : verrou en cours (`barrier_toggle_in_flight`, `barrier_no_effect`), absence de commande d'état (`barrier_without_state`), absence de bascule (`missing_action_command`).

### D2 — Verrou anti-double appui (B1, I-1, I-2, I-3 de 24-7)

- Le verrou de 60 s (`BARRIER_TOGGLE_IN_FLIGHT_TIMEOUT_S`) et la garde atomique (I-3) sont conservés.
- **Envoi depuis un état sûr** (0, 255, et les mouvements 252 / 254 transmis) : la libération est **inchangée** (I-1 : seul l'effet attendu `_BARRIER_EXPECTED_EFFECT` reçu après l'envoi libère ; I-2 après le délai).
- **Envoi depuis un état incertain** (253 ou hors table) : **n'importe quel changement d'état** reçu après l'envoi libère le verrou, c'est-à-dire tout événement dont l'état (de la table) diffère de l'état lu à l'envoi, quel que soit le sens. Si l'état lu était hors table, tout état de la table libère. Avant le délai sans changement : `barrier_toggle_in_flight`. Après le délai sans changement : `barrier_no_effect`, comme I-2. Sans cette règle, le verrou resterait bloqué à tort quand la logique Jeedom part dans l'autre sens.
- Mouvement 252 / 254 transmis : on garde l'effet attendu d'I-1 pour la direction demandée, **plus** l'arrêt (253) comme effet qui libère, puisque l'installation de référence arrête au lieu d'inverser. Sinon, après un arrêt, le verrou tiendrait 60 s puis passerait en `barrier_no_effect` jusqu'au mouvement suivant.
- **Aucun retoggle** : le plugin n'envoie jamais de seconde bascule de lui-même, ni pour corriger le sens, ni pour réessayer.

### D3 — Arrêt (`stop_cover`) : inchangé

Pas de bouton stop dans HA (`payload_stop: null`), `STOP` reçu refusé `missing_action_command`, comme aujourd'hui et comme HomeKit (porte de garage sans stop). Un arrêt par bascule dépendrait de la logique de chaque installation.

### D4 — Journalisation

- **Transmis sur un état incertain** (253 ou hors table) : une ligne **WARNING** `[SYNC-CMD]` lisible, émise juste avant l'envoi, avec `action=send_barrier_toggle_uncertain`, `reason_code=barrier_direction_delegated`, `requested=OPEN|CLOSE`, `last_state=stopped|unknown`, `raw_value=<valeur lue>`. La ligne `command_executed` habituelle suit (ou l'échec RPC habituel, 24.13).
- **Sens observé contraire à la demande**, après un envoi incertain ou un mouvement transmis : une ligne **WARNING** `reason_code=barrier_direction_mismatch`, avec `requested`, l'état observé et sa valeur brute, émise **une seule fois par envoi**, au premier événement de la table reçu après l'envoi et pendant la fenêtre du verrou. « Contraire » : `OPEN` demandé puis `closing` ou `closed` observé ; `CLOSE` demandé puis `opening` ou `open` observé. Un arrêt (253) observé après un mouvement transmis n'est **pas** un désaccord : c'est l'un des deux comportements admis (D1). Cette ligne n'entraîne **aucune** action.
- Envoi depuis un état sûr : journal inchangé (`command_executed` en INFO).
- Refus : `action=refuse_barrier_order` en WARNING, comme aujourd'hui.
- Aucun secret, aucun nom (CC-48).

## Critères d'acceptation

1. **AC1 — Table OPEN / CLOSE.** En mode `toggle_on_state`, pour chaque ligne de la table D1 (7 états × OPEN / CLOSE), le plugin envoie exactement une bascule `GB_TOGGLE` (`cmd::execCmd` sur la commande de bascule) quand la case dit « transmis », et aucune quand elle dit « refusé », avec le `reason_code` indiqué.
2. **AC2 — Jamais `GB_OPEN` ni `GB_CLOSE` en mode bascule** (test existant `test_gate_with_toggle_never_calls_gb_open_or_gb_close`, conservé).
3. **AC3 — STOP inchangé.** `STOP` est refusé `missing_action_command` dans les deux modes ; la configuration publiée garde `payload_stop: null` ; aucune bascule n'est envoyée.
4. **AC4 — Mode direct inchangé.** `_BARRIER_DIRECT_ALLOWED` et tous les tests du mode direct de 24-7 passent sans modification.
5. **AC5 — Verrou, envoi depuis un état sûr.** Comportement I-1 / I-2 / I-3 de 24-7 inchangé (tests existants conservés), avec un seul ajout : après un mouvement transmis (252 + OPEN, 254 + CLOSE), un 253 reçu après l'envoi libère le verrou.
6. **AC6 — Verrou, envoi incertain.** Après un envoi depuis 253 ou hors table, un événement reçu après l'envoi avec un état de la table différent de l'état lu libère le verrou, dans les **deux** sens (exemple : `CLOSE` envoyé depuis 253, puis 254 reçu : le verrou est libéré). Un événement antérieur à l'envoi, ou de même état, ne libère pas. Sans changement : `barrier_toggle_in_flight` avant 60 s, `barrier_no_effect` après.
7. **AC7 — Aucun retoggle.** Quels que soient les événements reçus après un envoi (sens contraire, arrêt, absence d'effet, expiration), le plugin n'appelle `cmd::execCmd` sur la bascule qu'une fois par ordre HA accepté.
8. **AC8 — Journal de l'envoi incertain.** Un envoi depuis 253 ou hors table écrit une ligne WARNING contenant `action=send_barrier_toggle_uncertain`, `reason_code=barrier_direction_delegated`, `requested=`, `last_state=` et `raw_value=` ; un envoi depuis un état sûr n'en écrit pas.
9. **AC9 — Journal du sens contraire.** Après un envoi incertain ou un mouvement transmis, le premier événement de la table reçu après l'envoi, s'il est de sens contraire (D4), écrit une seule ligne WARNING `reason_code=barrier_direction_mismatch`, sans action ; un événement dans le sens demandé, ou un 253 après un mouvement transmis, n'en écrit pas ; jamais plus d'une ligne par envoi.
10. **AC10 — Garde atomique.** Deux ordres concurrents du même équipement depuis 253 n'envoient qu'une bascule (variante de `test_concurrent_orders_send_a_single_toggle`).
11. **AC11 — Documentation.** `docs/fr_FR/index.md` (section « Portails et portes de garage ») et `docs/fr_FR/changelog_beta.md` décrivent la nouvelle règle de la bascule, sans parler d'« inversion » comme d'une certitude (formule : « la logique Jeedom décide »).
12. **AC12 — Preuve terrain** (Task 6) : sur la box de production, **en présence d'Alexandre**, d'abord portail fermé (OPEN puis CLOSE depuis l'iPad), ensuite seulement un cas 253 ; relevés avant / après ; la preuve distingue un refus du plugin d'un « rien envoyé » par le scénario.

## UI Impact

- **UI Impact:** Non — aucun fichier `desktop/` ni `core/ajax/`. Le changement est visible dans HA par le comportement des ordres « Ouvrir » / « Fermer » d'un portail, pas par l'écran du plugin.

## Tasks / Subtasks

- [ ] Task 0 — Pre-flight terrain (DEV/TEST ONLY — pas la release Market) — à faire par clawcode / ClaudeBox, hors session cloud
  - [ ] Dry-run : vérifier sans transférer : `./scripts/deploy-to-box.sh --dry-run`
  - [ ] Sélectionner le mode selon l'objectif de la story :
    - Vérification disparition entités HA sans republier : `./scripts/deploy-to-box.sh --stop-daemon-cleanup`
    - Cycle complet republication + validation discovery : `./scripts/deploy-to-box.sh --cleanup-discovery --restart-daemon`
    - Pour cette story (ordres seuls, aucune publication changée) : `./scripts/deploy-to-box.sh --restart-daemon` suffit.
  - [ ] Vérifier que le script se termine avec `Deploy complete.` ou `Stop+cleanup terminé.`

- [ ] Task 1 — Relevés en lecture seule avant le déploiement (ClaudeBox / clawbox, hors session cloud ; ne bloque pas le dev)
  - [ ] 1.1 Classer les 13 refus `refuse_barrier_order` de l'équipement 496 (02/12 → 21/12) par `reason_code`, `requested`, `last_state` et `raw_value`, avec leur horodatage.
  - [ ] 1.2 Confirmer sur l'export de production que l'équipement 496 est en `barrier_mode: toggle_on_state` (attendu depuis `53a6cda`, 02/11, voir « Date du passage ») ; consigner l'éventuel écart.
  - [ ] 1.3 Relever la valeur de la variable Jeedom `stop` (mémoire de sens du scénario 112) au moment de chaque refus en 253, si l'historique le permet, sinon sa valeur actuelle et la façon dont le scénario l'écrit et l'efface. **Avec 253 et sans mémoire valable, le scénario 112 n'envoie rien** : le correctif ne règle pas seul ce cas, et la preuve doit le distinguer.
  - [ ] 1.4 Consigner les relevés dans cette story (section « Relevés Task 1 »), identifiants seulement.

- [x] Task 2 — Tests rouges d'abord (AC1 à AC10) — `resources/daemon/tests/unit/test_story_24_19_barrier_toggle_parity.py` (nouveau)
  - [x] 2.1 Table paramétrée 7 états × OPEN / CLOSE (D1) : bascule envoyée ou non, `reason_code` du refus ; plus STOP dans les deux modes (AC3).
  - [x] 2.2 Verrou après envoi incertain : libéré dans les deux sens, non libéré par un événement antérieur ou de même état, `barrier_toggle_in_flight` puis `barrier_no_effect` sans changement (AC6).
  - [x] 2.3 Verrou après mouvement transmis : 253 libère, l'effet attendu libère, une valeur antérieure retardée ne libère pas (AC5).
  - [x] 2.4 Aucun retoggle sur toute la séquence d'événements (AC7).
  - [x] 2.5 Journaux : ligne `send_barrier_toggle_uncertain` (AC8) ; ligne `barrier_direction_mismatch` unique, absente dans le sens demandé et pour un 253 après mouvement (AC9).
  - [x] 2.6 Concurrence depuis 253 (AC10).

- [x] Task 3 — Table et garde (AC1, AC2, AC4) — `resources/daemon/sync/command.py`
  - [x] 3.1 Remplacer `_BARRIER_TOGGLE_ALLOWED` par la table D1 : refus seulement vers la position atteinte ou en cours d'atteinte ; 253 et `None` transmis. Mettre à jour le commentaire D3 bis (renvoi vers 24.19).
  - [x] 3.2 `_guard_barrier_toggle` : marquer l'envoi « incertain » (253 ou `None`) dans `_BarrierToggleInFlight` (nouveau champ, par exemple `uncertain: bool`) et écrire la ligne WARNING D4 avant de rendre la main.
  - [x] 3.3 `_barrier_refusal_reason` reste utilisé par le mode direct ; ne pas changer ses codes.

- [x] Task 4 — Verrou et sens contraire (AC5, AC6, AC7, AC9) — `resources/daemon/sync/command.py`
  - [x] 4.1 `_barrier_lock_refusal` : envoi incertain → tout état de la table différent de `sent_state` reçu après l'envoi libère ; mouvement transmis → `stopped` s'ajoute aux effets qui libèrent ; le reste est inchangé.
  - [x] 4.2 Détection du sens contraire (D4) sans aucun envoi ni appel à Jeedom : au premier événement de la table reçu après l'envoi, dans la fenêtre du verrou. Approche suggérée, au plus simple : une tâche asyncio par envoi concerné qui lit `state_synchronizer.last_event(eq_id, state_cmd_id)` (mémoire seule, déjà utilisé par le verrou) à intervalle court jusqu'au premier événement postérieur à l'envoi ou à l'expiration, écrit au plus une ligne, et s'arrête ; annulée proprement à l'arrêt du démon. Un crochet dans le chemin des événements d'état (`sync/state.py`) est acceptable s'il reste aussi simple et testé. Dans tous les cas : jamais de retoggle. Les instants comparés sont monotones (`time.monotonic()`, comme `sent_at` et `last_event`) ; les tests attendent ou annulent la tâche, pour ne laisser aucune tâche en suspens (pytest-asyncio).

- [x] Task 5 — Documentation (AC11) — `docs/fr_FR/index.md` (tableau « Portails et portes de garage », ligne bascule) et `docs/fr_FR/changelog_beta.md` (entrée datée) ; garde 25.4 si une ligne figée change (`tests/unit/test_story_25_4_non_regression.node.test.js`, lignes remplacées déclarées `REPLACED_BY_24_19`).

- [ ] Task 6 — Preuve terrain (clawcode, avec Alexandre présent ; après relecture de la PR par ClaudeBox, fusion et déploiement par `scripts/deploy-to-box.sh`) — **aucun ordre au portail sans Alexandre**
  - [ ] 6.0 Préalable bloquant : capteur d'ouverture réparé (4539 de nouveau vivant) et scénario 112 déclenché une seule fois par appui (voir Dev Notes « Défauts de l'installation »). Sinon, ne pas lancer la preuve.
  - [ ] 6.1 Avant : relever la version déployée (md5 des fichiers touchés), l'état 4543, la variable `stop`, l'état de `cover.jeedom2ha_496` dans HA et le journal du démon.
  - [ ] 6.2 Portail **fermé** (0) : OPEN depuis HA sur l'iPad → une bascule 4542, `command_executed`, mouvement puis `open`, capteur indépendant concordant ; puis CLOSE → une bascule, `closing` puis `closed`. Aucune ligne `send_barrier_toggle_uncertain` (états sûrs).
  - [ ] 6.3 Ensuite seulement, un cas **253** (créé par Alexandre selon sa procédure habituelle) : relever `stop` **avant** l'ordre ; envoyer l'ordre depuis HA ; attendu côté plugin : ligne `send_barrier_toggle_uncertain` puis `command_executed`, aucun `refuse_barrier_order`. Côté portail : le mouvement décidé par le scénario. **Si `stop` n'a pas de mémoire valable et que le portail ne bouge pas, c'est le scénario qui n'envoie rien, pas un refus du plugin** : le consigner tel quel, la preuve du plugin reste acquise par le journal.
  - [ ] 6.4 Si le sens observé contredit la demande : vérifier la ligne `barrier_direction_mismatch` et l'absence de seconde bascule.
  - [ ] 6.5 Après : remettre le portail dans l'état voulu par Alexandre ; relever le journal (0 ERROR) et l'état final ; consigner dans cette story (heures UTC, identifiants seulement).

## Dev Notes

### Fichiers

- `resources/daemon/sync/command.py` (modifié) : `_BARRIER_TOGGLE_ALLOWED` (l. 98), `_BarrierToggleInFlight`, `_barrier_lock_refusal`, `_guard_barrier_toggle`, `_log_barrier_refusal`, appel de la garde dans `handle_command_message` (vers la l. 300). Le mode direct (`_translate_barrier_command`, `_BARRIER_DIRECT_ALLOWED`) ne bouge pas.
- `resources/daemon/tests/unit/test_story_24_19_barrier_toggle_parity.py` (nouveau).
- `resources/daemon/tests/unit/test_story_24_7_portail_garage_cover.py` (modifié **seulement** pour les tests qui figent l'ancienne règle) : `test_toggle_is_sent_only_from_a_settled_end_position`, `test_toggle_refusal_is_logged` (cas 252, 254, 253). Les modifier pour la table D1, en gardant les cas encore valables (255 + OPEN, 0 + CLOSE, mouvement vers la position demandée). Aucun autre test de 24-7 ne doit changer ; si l'un casse, c'est une régression.
- `docs/fr_FR/index.md`, `docs/fr_FR/changelog_beta.md` (modifiés).
- `_bmad-output/implementation-artifacts/24-19-barriere-toggle-parite-homebridge.md`, `_bmad-output/implementation-artifacts/sprint-status.yaml` (statuts).

### Briques existantes à réutiliser (ne pas réinventer)

- `barrier_state()` et `is_barrier_state_command()` (`sync/readback.py`) : table 0/252/253/254/255, `None` hors table.
- `_read_info_value()` : relecture fraîche (I3) par `cmd::execCmd` sur l'info, déjà utilisée par la garde.
- `state_synchronizer.last_event(eq_id, cmd_id)` (`sync/state.py:455`) : `(instant monotone, valeur)` du dernier événement reçu ; `_barrier_event_state_since()` l'emploie déjà.
- `_log_cmd()` (`sync/command.py`, vers la l. 1790) : format `[SYNC-CMD]` commun, à utiliser pour les deux nouvelles lignes.
- Fixtures et doubles des tests de 24-7 (`test_story_24_7_portail_garage_cover.py`, `barrier_state_corpus.py`).

### Garde-fous

- Ne pas toucher au mapping (`mapping/cover.py`), à la configuration publiée, au topic d'état ni au capteur « État » compagnon (#412) : seule la décision d'envoyer change.
- Pas de nouvelle commande Jeedom appelée ; pas de lecture de la variable `stop` par le plugin (elle est propre à une installation).
- Le verrou vit en mémoire du démon ; un redémarrage le perd (déjà documenté en 24-7).
- Aucun nom réel, aucune IP, aucun secret dans le code, les tests, la doc ou la PR (CC-48).

### Défauts de l'installation relevés par ClawBox (21/12) — hors périmètre plugin

- Le capteur d'ouverture du portail (deCONZ) est muet depuis le 19/12 11:23 : l'info **4539** est gelée à 1.
- Depuis le 19/12 23:43, le scénario **112** est déclenché deux fois par appui (**4541** à 0 puis 1 en une seconde) ; le second passage arrête le portail.
- Ces deux défauts sont côté installation, pas plugin : la story ne les corrige pas et le code ne doit pas les contourner.
- Conséquence : la preuve terrain (Task 6) attend que le capteur soit réparé (4539 de nouveau vivant) et que le double déclenchement du scénario 112 ait disparu ; sinon un arrêt ou une absence de mouvement ne pourrait pas être attribué au plugin.

### Dev Agent Guardrails

#### Guardrail — Déploiement terrain (DEV/TEST ONLY)

- Utiliser **exclusivement** `scripts/deploy-to-box.sh` pour tout test sur la box Jeedom réelle
- Ne jamais improviser de rsync ad hoc, copie SSH manuelle ou procédure parallèle
- Référence complète modes + cycle validé terrain :
  `_bmad-output/implementation-artifacts/jeedom2ha-test-context-jeedom-reel.md`
- Cycle canonique (NON remplacé par le script) : `main → beta → stable → Jeedom Market`
- Session cloud : aucun accès box / HA / SSH ; Task 0, Task 1 et Task 6 hors session cloud.

### Retour arrière

Revenir au commit précédent et redéployer par `scripts/deploy-to-box.sh --restart-daemon` : aucune donnée, aucune publication HA ni aucun état persistant n'est modifié par cette story.

### Project Structure Notes

- Conforme à la structure du démon (`resources/daemon/sync/`) et à la convention de nommage des tests par story (`test_story_<epic>_<story>_*.py`).
- Écart assumé : la règle D3 bis de 24-7 est révisée (traçabilité : commentaire du code et section D1 ci-dessus).

### References

- [Source: _bmad-output/implementation-artifacts/24-7-portail-et-garage-cover.md#Décisions] (D3, D3 bis, D7), « Faits établis après la relecture de la PR #368 », « Corrections après relecture » (I-1, I-2, I-3), « Preuves terrain »
- [Source: resources/daemon/sync/command.py] `_BARRIER_TOGGLE_ALLOWED`, `_guard_barrier_toggle`, `_barrier_lock_refusal`
- [Source: resources/daemon/sync/readback.py] `barrier_state`, `BARRIER_MODES`
- [Source: docs/fr_FR/index.md#portails-et-portes-de-garage]
- [Source: _bmad-output/planning-artifacts/epics-projection-engine.md] Epic 24 (parité HomeKit, CC-33)

## Dev Agent Record

### Agent Model Used

Claude (session cloud déléguée, dev-story BMAD, Tasks 2 à 5).

### Debug Log References

- **Rouge initial (TDD, avant toute modification de `sync/command.py`)** : nouveau fichier `test_story_24_19_barrier_toggle_parity.py` : **77 tests en échec, 18 réussis** (95 collectés). Causes : ordres refusés par l'ancienne règle D3 bis (`assert False is True`, 73 cas) ; `_barrier_watchers` absent (veille du sens contraire) ; `_BARRIER_TOGGLE_ALLOWED` sans `stopped`. Les 18 réussis sont des garde-fous inchangés (refus 254/255, STOP, lecture en échec, etc.). S'y ajoutent **6 échecs** dans `test_story_24_7_portail_garage_cover.py` (test de la table réécrit pour D1, cas 253/252/254/hors table). Commit rouge : 5218c18.
- **Vert** : nouveau fichier 95 passed ; 24-7 : 129 passed ; flake8 propre ; suite complète (`pytest tests/ resources/daemon/tests`) : 3926 passed, 38 skipped ; tests Node 25.4 : 11 pass.
- Écart de périmètre signalé et tranché par Alexandre pendant la session : `test_refusal_is_not_replayed_when_the_state_changes_later` (24-7) fixait « CLOSE depuis 254 refusé », contraire à D1/AC1. Seule la valeur relue a changé (0 au lieu de 254), l'intention du test (refus non rejoué) est conservée.

### Completion Notes List

- Tasks 2 à 5 faites. **Tasks 0, 1 et 6 (pré-vol terrain, relevés de production, preuve terrain) laissées hors session cloud, non cochées.**
- `sync/command.py` : `_BARRIER_TOGGLE_ALLOWED` = table D1 (253 et hors table transmis) ; `_BarrierToggleInFlight.uncertain` ; `_barrier_releases` (D2 : envoi incertain libéré par tout état de la table différent de l'état lu ; mouvement transmis : effet attendu + arrêt 253) ; WARNING `send_barrier_toggle_uncertain` / `barrier_direction_delegated` avant l'envoi ; veille asyncio par envoi incertain ou en mouvement (`_barrier_direction_watch`, lecture mémoire de `last_event` seule, intervalle `BARRIER_DIRECTION_WATCH_INTERVAL_S`), au plus une ligne WARNING `barrier_direction_mismatch`, annulée par `stop()`. Choix 4.2 : tâche asyncio, `sync/state.py` non touché. Aucun retoggle, aucune nouvelle commande Jeedom, mode direct et `_barrier_refusal_reason` inchangés.
- Docs : section « Portails et portes de garage » et `changelog_beta.md` (formule « la logique Jeedom décide »).
- Garde 25.4 : lignes retirées de `command.py` et des tests 24-7 déclarées `REPLACED_BY_24_19` ; tests Node 25.4 verts.

- 2026-12-22 — create-story (clawcode) : ultimate context engine analysis completed - comprehensive developer guide created.

### File List

- `resources/daemon/sync/command.py` (modifié)
- `resources/daemon/tests/unit/test_story_24_19_barrier_toggle_parity.py` (nouveau)
- `resources/daemon/tests/unit/test_story_24_7_portail_garage_cover.py` (modifié : deux tests de la table D1 + `test_refusal_is_not_replayed_when_the_state_changes_later`)
- `tests/unit/test_story_25_4_non_regression.node.test.js` (`REPLACED_BY_24_19`)
- `docs/fr_FR/index.md`, `docs/fr_FR/changelog_beta.md` (modifiés)
- `_bmad-output/implementation-artifacts/24-19-barriere-toggle-parite-homebridge.md`, `_bmad-output/implementation-artifacts/sprint-status.yaml`

## Change Log

- 2026-12-22 — create-story (clawcode, BMAD 6.1) : constat du 21/12, décisions D1 à D4 validées par ClaudeBox (21/12 23:59, avec ses trois précisions : formule « la logique Jeedom décide », Task 1 étendue à la variable `stop`, ordre de la preuve terrain) ; story `ready-for-dev`.
- 2026-12-22 — dev-story (session cloud) : Tasks 2 à 5 (tests rouges puis code, verrou, veille du sens contraire, documentation) ; Tasks 0, 1 et 6 hors session cloud ; statut `review`.

---
stepsCompleted: ['step-01-validate-prerequisites', 'step-02-design-epics', 'step-03-create-stories', 'step-04-final-validation']
inputDocuments:
  - '_bmad-output/planning-artifacts/prd.md'
  - '_bmad-output/planning-artifacts/architecture-projection-engine.md'
  - '_bmad-output/planning-artifacts/architecture-delta-review-prd-final.md'
  - '_bmad-output/planning-artifacts/epic-5-lifecycle-matrix.md'
  - '_bmad-output/planning-artifacts/sprint-change-proposal-2026-06-07.md'
  - '_bmad-output/planning-artifacts/homebridge-homekit-vs-ha-delta-2026-06-07.md'
  - '_bmad-output/planning-artifacts/sprint-change-proposal-2026-06-30-energy-dashboard-ha.md'
workflowType: 'epic_planning'
workflow: 'create-epics-and-stories'
project: 'jeedom2ha'
phase: 'cycle_moteur_projection_explicable'
date: '2026-06-07'
status: 'complete'
---

# jeedom2ha — Décomposition en Epics et Stories
## Cycle : Moteur de projection explicable

Ce document décompose les exigences du PRD final, de l'architecture du moteur de projection et de la revue de delta en epics et stories. Il constitue le contrat de planification pour le cycle **moteur de projection explicable**.

---

## Inventaire des exigences

### Exigences fonctionnelles

**Feature 0 — Contrat global du pipeline**

FR1: L'utilisateur peut s'appuyer sur un pipeline canonique à 5 étapes pour toute décision de projection.
FR2: Le système peut évaluer chaque équipement dans un ordre stable : éligibilité, mapping candidat, validation HA, décision de publication, publication MQTT.
FR3: Le système peut arrêter l'évaluation à la première étape bloquante et retenir cette étape comme cause principale canonique.
FR4: Le système peut restituer, pour chaque équipement, l'étape la plus avancée atteinte dans le pipeline.
FR5: Le mainteneur peut relier une décision de projection à ses entrées source, à son résultat intermédiaire et à son résultat final.

**Feature 1 — Étape 1 : Éligibilité**

FR6: L'utilisateur peut définir le périmètre d'éligibilité via les règles de scope existantes du produit.
FR7: Le système peut déterminer si un équipement est éligible avant tout mapping.
FR8: Le système peut distinguer un équipement inéligible d'un équipement éligible mais non projetable.
FR9: Le système peut classer les causes d'inéligibilité dans des catégories distinctes et stables.
FR10: L'utilisateur peut consulter, pour tout équipement exclu avant le début du mapping, un diagnostic qui indique l'étape 1 comme point de blocage, le motif d'exclusion canonique et, lorsque l'exclusion relève d'un choix utilisateur, l'action de scope applicable.

**Feature 2 — Étape 2 : Mapping candidat**

FR11: Le système peut produire un candidat de projection HA à partir d'un équipement Jeedom éligible.
FR12: Le système peut exprimer le niveau de confiance associé à un candidat de mapping.
FR13: Le système peut signaler qu'aucun mapping exploitable n'a pu être produit pour un équipement pourtant éligible.
FR14: L'utilisateur peut distinguer un échec de mapping d'un refus ultérieur du pipeline.
FR15: Le mainteneur peut faire évoluer les règles de mapping sans modifier l'ordre canonique des étapes.

**Feature 3 — Étape 3 : Validation HA obligatoire**

FR16: Le système peut vérifier qu'un candidat de projection satisfait les contraintes structurelles du composant HA cible avant toute publication.
FR17: Le système peut identifier les informations manquantes ou incompatibles qui empêchent une projection HA valide.
FR18: L'utilisateur peut voir qu'un équipement a été compris par le moteur mais rejeté parce que la projection HA serait invalide.
FR19: Le système peut refuser explicitement toute publication lorsque la validation HA échoue.
FR20: Le mainteneur peut distinguer un composant HA inconnu du moteur d'un composant connu mais mal alimenté par les données Jeedom.

**Feature 4 — Étape 4 : Décision de publication**

FR21: Le système peut prendre une décision de publication uniquement après réussite des étapes 1 à 3.
FR22: Le système peut porter en étape 4 la décision finale de publication à partir d'une projection déjà modélisée et validée.
FR23: Le système peut appliquer en étape 4 des politiques produit explicites, des exceptions de gouvernance et des overrides autorisés sans les confondre avec la validité structurelle HA.
FR24: L'utilisateur peut distinguer un blocage de décision de publication explicite d'un composant HA invalide, inconnu ou d'un échec de mapping.
FR25: L'utilisateur expert peut appliquer les overrides avancés autorisés par le produit sans effacer la décision native du moteur. _(post-MVP)_

**Feature 5 — Étape 5 : Publication MQTT et résultat**

FR26: Le système peut publier vers Home Assistant uniquement les projections explicitement autorisées par l'étape 4.
FR27: Le système peut enregistrer séparément le résultat de publication technique et la décision produit qui l'a précédé.
FR28: L'utilisateur peut distinguer un échec d'infrastructure d'un refus de projection décidé par le moteur.
FR29: Le système peut enrichir le diagnostic d'un équipement avec le résultat de publication effectif.
FR30: Le système peut empêcher qu'un échec technique masque la cause principale de décision déjà établie par les étapes amont.

**Feature 6 — Diagnostic explicable et actionnable**

FR31: L'utilisateur peut consulter, pour chaque équipement, un diagnostic de projection comprenant au minimum le statut de projection, l'étape de blocage ou l'étape la plus avancée atteinte, la cause principale canonique et, lorsqu'elle existe, l'action proposée.
FR32: Le système peut traduire chaque cause moteur canonique en un couple stable `cause_label` / `cause_action`, avec `cause_label` toujours renseigné et `cause_action` renseigné uniquement lorsqu'une remédiation utilisateur existe.
FR33: Le système peut expliquer explicitement lorsqu'aucune action utilisateur directe n'est possible.
FR34: Le système peut préserver le contrat 4D existant tout en ajoutant les informations de validité de projection.
FR35: L'utilisateur peut voir une seule cause principale canonique par équipement à un instant donné.

**Feature 7 — Registre HA et gouvernance**

FR36: Le mainteneur peut gérer un registre des composants HA séparé de la logique de mapping.
FR37: Le système peut différencier les états « composant connu », « composant validable » et « composant ouvert ».
FR38: Le mainteneur peut ajouter progressivement un composant au registre dans un cadre de gouvernance explicite, sans faire du registre une frontière produit arbitraire.
FR39: Le système peut considérer comme ouvrable dans le cycle tout composant dont les contraintes sont modélisées dans le registre HA, dont la validation structurelle aboutit sur des cas nominaux représentatifs, et dont l'ouverture ne crée pas de régression sur le diagnostic canonique.
FR40: Le mainteneur peut vérifier qu'un composant n'est marqué « ouvert » que si trois conditions sont satisfaites simultanément : contraintes présentes dans le registre, mapping candidat défini pour les cas visés, et validation couverte par des cas nominaux et des cas d'échec sans régression sur le contrat 4D.

**Feature 8 — Validation, testabilité et rétrocompatibilité**

FR41: Le mainteneur peut tester chaque étape du pipeline indépendamment.
FR42: Le mainteneur peut valider l'ouverture d'un composant HA par des cas nominaux et des cas d'échec représentatifs.
FR43: Le système peut conserver la compatibilité des `reason_code` existants tout en ajoutant de nouveaux motifs liés à la validité HA.
FR44: Le système peut exposer un contrat de diagnostic dont les champs canoniques (`reason_code`, `cause_code`, `cause_label`, `cause_action`, étape de pipeline, statut) restent stables d'une version à l'autre, hors ajouts additifs documentés, pour permettre des tests de non-régression.
FR45: Le mainteneur peut vérifier qu'une évolution du registre, du mapping ou de la validation ne dégrade pas le contrat 4D ni la hiérarchie des causes.

---

### Exigences non fonctionnelles

NFR1: À entrées identiques, le moteur doit produire 100% des mêmes décisions de projection, étapes de blocage et causes principales canoniques sur le corpus de non-régression de référence, vérifié par exécution répétée du même jeu de cas.
NFR2: Le taux de publications autorisées avec une validation HA négative doit être de 0%, vérifié par tests de pipeline couvrant les cas de validation positive et négative.
NFR3: 100% des équipements traités doivent recevoir un résultat explicite de pipeline, y compris en cas d'échec, vérifié sur le corpus de tests couvrant cas nominaux, ambiguïtés, invalidités HA et incidents d'infrastructure.
NFR4: Pour 100% des équipements diagnostiqués, une seule classe d'échec canonique doit être exposée comme cause principale à un instant donné.
NFR5: 100% des composants HA ouverts doivent satisfaire les contraintes structurelles de leur entrée de registre et du contrat MQTT Discovery correspondant sur les cas nominaux couverts.
NFR6: Le cycle doit introduire 0 source de vérité métier concurrente à Jeedom.
NFR7: Le contrat 4D existant doit rester rétrocompatible à 100% pour les consommateurs actuels sur le corpus de non-régression V1.1.
NFR8: 0 `reason_code` historique ne doit être renommé, supprimé ou voir son sens inversé ; toute extension doit être additive et documentée.
NFR9: Chacune des 5 étapes du pipeline doit disposer d'au moins un cas nominal et un cas d'échec exécutables en isolation dans la suite de tests de référence.
NFR10: 100% des ouvertures de nouveaux composants HA doivent être accompagnées, dans le même incrément, d'au moins un cas nominal, un cas d'échec de validation et un test de non-régression diagnostic.
NFR11: 0 évolution du registre, du mapping ou de la validation ne doit être acceptée si le corpus de non-régression du diagnostic canonique présente une régression.
NFR12: Les artefacts de décision utilisés par les vérifications automatiques doivent conserver un schéma canonique stable sur 100% des tests de cohérence, hors ajouts additifs documentés.

---

### Exigences additionnelles — Architecture

**Structure du MappingResult (D1)**

AR1: Le `MappingResult` doit contenir trois sous-blocs strictement bornés par étape : `mapping` (étape 2), `projection_validity` (étape 3), `publication_decision` (étape 4). Chaque étape écrit exclusivement dans son sous-bloc.

AR2: Même en cas d'échec d'une étape précédente, les sous-blocs suivants doivent être présents avec un statut explicite (ex. `is_valid: None, reason_code: "skipped_no_mapping_candidate"`). Aucun trou implicite dans le diagnostic.

**Séparation des responsabilités (D2)**

AR3: La validation HA doit résider dans un nouveau module physiquement séparé : `resources/daemon/validation/ha_component_registry.py`. Ce module n'importe pas depuis `mapping/`, `discovery/`, ni `transport/`.

**Registre statique HA (D3)**

AR4: `HA_COMPONENT_REGISTRY` est un dict Python statique listant les composants connus avec leurs `required_fields` et `required_capabilities`. `PRODUCT_SCOPE` est la liste des composants ouverts dans le cycle courant.

AR5: Valeur de départ de `PRODUCT_SCOPE` pour ce cycle : `["light", "cover", "switch"]`. Tout composant `validable` du registre peut y être ajouté si et seulement si FR40 est satisfait dans ce cycle.

**Registre HA — 3 états verrouillés (Delta Point 1)**

AR6: Les trois états du registre sont : `connu` (entrée dans `HA_COMPONENT_REGISTRY`) / `validable` (`validate_projection()` aboutit positivement sur des cas nominaux représentatifs) / `ouvert` (présent dans `PRODUCT_SCOPE` après satisfaction simultanée des 3 conditions de FR40). La séquence est stricte : `connu` → `validable` → `ouvert`.

**Fonction pure de validation (D4)**

AR7: `validate_projection(ha_entity_type: str, capabilities: MappingCapabilities) → ProjectionValidity` est une fonction pure sans effet de bord, testable sans dépendance MQTT, Jeedom ou daemon.

**Migration additive des reason_codes (D5)**

AR8: Nouveaux reason_codes à introduire (classe 2 — validité HA) : `ha_missing_command_topic`, `ha_missing_state_topic`, `ha_missing_required_option`, `ha_component_unknown`. Nouveau reason_code (classe 3 — scope produit) : `ha_component_not_in_product_scope`. Aucun code existant n'est renommé ou supprimé.

**Contrat formel de l'étape 4 (Delta Point 2)**

AR9: L'étape 4 ne revalide pas la projection HA. Elle arbitre uniquement la publication finale à partir de 4 inputs : `projection_validity.is_valid` (hérité de l'étape 3, non réévalué), `confidence_policy` (politique de confiance), `PRODUCT_SCOPE` (gouvernance d'ouverture), overrides autorisés (étape 1 uniquement pour ce cycle). Deux raisons distinctes de `should_publish=False` : `low_confidence` (politique produit) et `ha_component_not_in_product_scope` (gouvernance d'ouverture) — diagnostics utilisateur distincts au sens de FR24.

**Insertion dans le sync handler (D7)**

AR10: Le handler `_do_handle_action_sync()` dans `http_server.py` appelle `validate_projection()` entre `map()` et `decide_publication()`. Le pipeline ne court-circuite jamais : même si `validate_projection` retourne `is_valid=False`, `decide_publication()` est toujours appelée et produit une `PublicationDecision(should_publish=False)` explicite.

**Diagnostic étendu (D8)**

AR11: `_build_traceability()` est enrichi par ajout pur du sous-bloc `projection_validity`. Aucun champ existant n'est supprimé, renommé ou déplacé. Les nouveaux `reason_code` de classe 2 alimentent le contrat 4D via `reason_code_to_cause()` dans `cause_mapping.py`.

**Overrides (D6)**

AR12: Les overrides utilisateur (inclusion/exclusion scope) restent à l'étape 1 pour ce cycle. Les overrides avancés inter-étapes (FR25 — forcer type HA ou publier malgré confiance insuffisante) sont post-MVP, explicitement différés.

**Invariant de gouvernance de cycle (NFR10 — Delta Point 3)**

AR13: Toute modification de `PRODUCT_SCOPE` (ajout d'un composant ouvert) exige, dans le même incrément : tests FR40 (cas nominal + cas d'échec validation + test de non-régression diagnostic). C'est un acceptance criterion obligatoire pour toute story touchant `PRODUCT_SCOPE`.

---

### Exigences UX

_Aucun document UX spécifique au cycle moteur de projection n'a été identifié. Les contraintes UX existantes (contrat 4D, présentation cause principale) sont portées par les FRs ci-dessus. Toute story impactant une surface critique devra inclure un artefact visuel prescriptif et un gate terrain avant "done"._

---

### Carte de couverture des exigences fonctionnelles

| FRs | Epic | Résumé |
|---|---|---|
| FR1-FR5 | Epic 1 | Feature 0 — Contrat global du pipeline à 5 étapes |
| FR6-FR10 | Epic 1 | Feature 1 — Éligibilité formalisée |
| FR11-FR15 | Epic 2 | Feature 2 — Mapping candidat découplé |
| FR16-FR20 | Epic 3 | Feature 3 — Validation HA (sous-capacité A) |
| FR36-FR40 | Epic 3 | Feature 7 — Registre HA et gouvernance (sous-capacité B) |
| FR21-FR24 | Epic 4 | Feature 4 — Décision de publication explicite |
| FR41-FR45 | Epic 4 | Feature 8 — Testabilité et rétrocompatibilité |
| FR25 | _(post-MVP — hors cycle)_ | Overrides avancés inter-étapes |
| FR26-FR30 | Epic 5 | Feature 5 — Publication MQTT orchestrée |
| FR31-FR35 | Epic 6 | Feature 6 — Diagnostic explicable et actionnable |
| FR46-FR50 | pe-epic-12 | Feature 9 — Restitution d'état runtime Jeedom → HA |
| Energy HA statistics / W-kWh auto-discovery | pe-epic-13 | SCP 2026-06-30 — Energie HA exploitable : statistiques, prises mesureuses et auto-decouverte W/kWh |
| Parité générique FAN_* -> switch (composant `switch` déjà ouvert) | pe-epic-14 | SCP 2026-07-04 — Parité générique FAN_STATE/FAN_ON/FAN_OFF -> switch family (formalisation rétroactive 2026-07-05, cf. retro pe-epic-14) |

**NFR coverage :**

| NFR | Epic principal | Note |
|---|---|---|
| NFR1 (déterminisme 100%) | Epic 1 | Pipeline ordonné + fonctions pures |
| NFR2 (0% publication avec validation HA négative) | Epic 3 | Contrat de `validate_projection()` |
| NFR3 (100% résultat explicite) | Epic 1 + Epic 6 | Trace complète (AR2) + diagnostic final |
| NFR4 (cause principale unique) | Epic 1 + Epic 4 | Ordre stable du pipeline |
| NFR5 (composants ouverts = contraintes satisfaites) | Epic 3 | FR40 comme AC obligatoire |
| NFR6 (0 source de vérité concurrente) | Fondation verrouillée V1.1 (hors cycle) | |
| NFR7 (4D rétrocompatible 100%) | Epic 4 + Epic 6 | D5 + P7 |
| NFR8 (0 reason_code renommé) | Epic 4 | Migration additive uniquement |
| NFR9 (min. 1 cas nominal + 1 cas échec par étape) | Epic 4 (gate stories) | AC obligatoire nommé dans chaque story pipeline |
| NFR10 (ouverture composant = même incrément + tests) | Epic 3 | AR13 — AC d'ouverture obligatoire PRODUCT_SCOPE |
| NFR11 (0 régression corpus non-régression) | Epic 4 (gate avant done) | Corpus de non-régression posé dans Epic 4 |
| NFR12 (schéma diagnostic stable) | Epic 4 + Epic 6 | D1 + P7 |

---

## Liste des epics

### Epic 1 — Le pipeline canonique établit un contrat de décision déterministe — l'éligibilité est sa première étape formalisée

**Valeur utilisateur :** L'utilisateur peut s'appuyer sur un moteur de projection déterministe dont l'ordre d'évaluation est stable et testable. L'étape d'éligibilité est la première décision formelle du moteur : tout équipement reçoit un résultat explicite — éligible ou non, avec la cause catégorisée. La structure MappingResult à sous-blocs bornés est le contrat de transport de toutes les décisions du pipeline.

**Résultat observable :** Le contrat du pipeline à 5 étapes est formalisé (Feature 0). L'éligibilité est la première étape : tout équipement reçoit un résultat explicite avec cause catégorisée (Feature 1). La structure MappingResult à sous-blocs strictement bornés est établie comme contrat de transport. Aucun équipement inéligible n'entre dans le mapping. L'étape 1 est testable en isolation.

**FRs couverts :** FR1, FR2, FR3, FR4, FR5 (Feature 0 — contrat global), FR6, FR7, FR8, FR9, FR10 (Feature 1 — éligibilité)

**ARs clés :** AR1 (MappingResult sous-blocs bornés), AR2 (trace complète sans trou implicite — `is_valid: None` si skipped)

**NFRs directement adressés :** NFR1 (déterminisme — pipeline ordonné), NFR3 (100% résultat explicite — fondation posée ici), NFR9 (étape 1 : au moins un cas nominal + un cas d'échec en isolation)

**Invariants à porter en stories :**
- La séquence `connu → validable → ouvert` du registre HA (AR6) est un contexte de contrat pour les stories futures — non implémentée ici
- `projection_validity` avant `publication_decision` : le MappingResult doit le refléter structurellement dès cette fondation

---

### Epic 2 — Le moteur produit un candidat de mapping structuré sans présupposer la validité HA

**Valeur utilisateur :** Le mainteneur peut faire évoluer les règles de mapping sans modifier l'ordre canonique des étapes. Chaque équipement éligible reçoit un candidat de projection annoté (type HA cible, niveau de confiance, raison) dans un sous-bloc borné. L'utilisateur distingue un échec de mapping d'un refus ultérieur du pipeline — ce n'est pas la même cause, ce n'est pas le même diagnostic.

**Résultat observable :** Le mapping s'exécute exclusivement après l'éligibilité, écrit dans son seul sous-bloc, produit un candidat ou un refus catégorisé. Les sous-blocs `projection_validity` et `publication_decision` sont présents mais skipped (AR2). L'étape 2 est testable en isolation.

**FRs couverts :** FR11, FR12, FR13, FR14, FR15 (Feature 2 — mapping candidat)

**ARs clés :** P2 (isolation sous-blocs — lecture seule sur sous-blocs précédents), P3 (nommage reason_codes — convention existante pour classe 1 : `no_mapping`, `ambiguous_skipped`, etc.)

**NFRs directement adressés :** NFR9 (étape 2 : au moins un cas nominal + un cas d'échec en isolation)

**Invariants à porter en stories :**
- Cause principale = mapping si l'échec survient ici — non présupposée par une invalidité HA latente
- Le mapping ne touche pas au registre HA ni à `PRODUCT_SCOPE` (dépendance strictement unidirectionnelle : mapping → registre dans Epic 3)

---

### Epic 3 — Deux sous-capacités distinctes : la validation HA est obligatoire avant publication, et le registre gouverne l'ouverture des composants

**Valeur utilisateur :** L'utilisateur voit qu'un équipement est "compris par le moteur mais invalide côté HA" — ce n'est pas un échec de mapping, c'est une contrainte structurelle externe. Le mainteneur peut modéliser les contraintes de tout composant HA dans un registre gouverné à 3 états (`connu → validable → ouvert`) et ouvrir un composant selon un contrat de gouvernance vérifiable, pas une liste fermée arbitraire.

**Structure interne — deux sous-capacités à décliner en stories séparées :**

**Sous-capacité A — Validation HA (Feature 3) :** `validate_projection()` est une fonction pure testable sans dépendance MQTT/Jeedom. Elle vérifie que le candidat de mapping satisfait les contraintes structurelles du composant HA cible. Un échec produit un reason_code de classe 2 distinct de la classe 1 (mapping). Aucune publication ne peut contourner cette étape.

**Sous-capacité B — Registre HA et gouvernance d'ouverture (Feature 7) :** `HA_COMPONENT_REGISTRY` contient les composants connus avec leurs contraintes. `PRODUCT_SCOPE` liste les composants ouverts. Les 3 états (`connu`, `validable`, `ouvert`) sont strictement distincts des étapes du pipeline et non confondus dans le diagnostic. L'ouverture d'un composant satisfait simultanément les 3 conditions de FR40.

**Résultat observable :** Module `validation/` créé et séparé physiquement. `validate_projection()` testable en isolation. Registre initial populé avec les composants connus de l'architecture. `PRODUCT_SCOPE` de départ = `["light", "cover", "switch"]`. Tout composant `validable` du registre peut être ajouté si FR40 est satisfait dans le cycle courant. Aucune publication ne passe si l'étape 3 est négative.

**FRs couverts :**
- FR16, FR17, FR18, FR19, FR20 (Feature 3 — Validation HA — sous-capacité A)
- FR36, FR37, FR38, FR39, FR40 (Feature 7 — Registre HA et gouvernance — sous-capacité B)

**ARs clés :** AR3 (module `validation/` séparé), AR4 (registre statique), AR5 (PRODUCT_SCOPE de départ), AR6 (3 états verrouillés — delta point 1 — item 14 architecture fermé), AR7 (`validate_projection` fonction pure), AR8 (reason_codes `ha_missing_*` + `ha_component_unknown` — classe 2), AR13 (NFR10 comme AC obligatoire pour toute modification de PRODUCT_SCOPE)

**NFRs directement adressés :** NFR2 (0% publication avec validation négative), NFR5 (composants ouverts = contraintes satisfaites), NFR10 (ouverture = même incrément + tests FR40)

**Invariants à porter en stories :**
- `PRODUCT_SCOPE` part de `["light", "cover", "switch"]` — pas un plafond, frontière `governed-open` (AR6)
- 3 états distincts des étapes du pipeline : un composant peut être `connu` dans le registre sans qu'aucun équipement ait encore passé l'étape 3 (AR6)
- `validate_projection` : `(ha_entity_type, capabilities) → ProjectionValidity` — aucun effet de bord (AR7)
- Toute modification de `PRODUCT_SCOPE` exige les tests FR40 dans le même incrément (AR13)

---

### Epic 4 — La décision de publication est explicite et le contrat de testabilité/rétrocompatibilité est garanti

**Valeur utilisateur :** L'utilisateur distingue deux causes distinctes de non-publication après une projection structurellement valide : politique produit (`low_confidence`) ou gouvernance d'ouverture (`ha_component_not_in_product_scope`) — deux `cause_label` distincts, diagnostics différents. La migration des `reason_code` est additive : aucun code existant n'est cassé. Le mainteneur peut tester chaque étape du pipeline en isolation et vérifier qu'aucune évolution ne régresse le contrat 4D ni la hiérarchie des causes.

**Pourquoi la Feature 8 (testabilité/rétrocompatibilité) est portée ici et non comme transverse faible :** FR41-FR45 ne sont pas des AC génériques applicables de façon diffuse. FR41-FR42 posent le corpus de non-régression de référence — ce corpus doit exister avant que l'orchestration complète du pipeline (Epic 5) et le diagnostic final (Epic 6) soient validés. FR43-FR45 sont le contrat même de la décision de publication : les reason_codes, le contrat 4D et le schéma diagnostic stable sont les invariants que `decide_publication()` et `cause_mapping.py` doivent respecter. Dissocier Feature 8 de Feature 4 créerait le risque que la rétrocompatibilité soit traitée comme un ajout tardif plutôt que comme le contrat de référence qu'elle est.

**Résultat observable :** `decide_publication()` produit toujours un motif explicite. Les nouveaux reason_codes s'ajoutent sans régression. Le corpus de non-régression des 5 étapes est posé et exécutable. Le contrat 4D est rétrocompatible à 100% sur le corpus V1.1. FR25 (overrides avancés) : post-MVP, aucun code dans ce cycle.

**FRs couverts :**
- FR21, FR22, FR23, FR24 (Feature 4 — Décision de publication) — FR25 hors cycle
- FR41, FR42, FR43, FR44, FR45 (Feature 8 — Testabilité et rétrocompatibilité)

**ARs clés :** AR9 (contrat formel étape 4 — delta point 2 fermé : étape 4 ne revalide pas la projection HA), AR12 (overrides à l'éligibilité uniquement)

**NFRs directement adressés :** NFR4 (cause principale unique), NFR7 (4D rétrocompatible), NFR8 (0 reason_code renommé), NFR9 (corpus de non-régression complet sur les 5 étapes), NFR11 (gate avant done — corpus doit passer), NFR12 (schéma diagnostic stable)

**Invariants à porter en stories :**
- L'étape 4 **ne revalide pas** la projection HA — `projection_validity.is_valid` est consommé comme fait établi (AR9)
- Deux `cause_label` distincts : `low_confidence` (politique produit) vs `ha_component_not_in_product_scope` (gouvernance d'ouverture)
- Nouveau reason_code `ha_component_not_in_product_scope` (classe 3) ajouté sans supprimer `no_supported_generic_type` existant (AR8)
- Le corpus de non-régression posé ici est la gate de tous les epics suivants

**Note UX :** Toute story modifiant la présentation du diagnostic (cause_label, cause_action) sur une surface critique requiert un artefact visuel prescriptif et un gate terrain avant done.

---

### Epic 5 — Les projections autorisées sont publiées vers Home Assistant avec un résultat technique traçable

**Valeur utilisateur :** L'utilisateur voit ses équipements structurellement projetables apparaître dans Home Assistant. Un échec d'infrastructure (broker MQTT indisponible) est distingué d'un refus décidé par le moteur : la cause principale canonique établie par les étapes amont n'est jamais masquée par un incident technique. Le résultat de publication est enregistré séparément de la décision produit.

**Résultat observable :** Le sync handler orchestre le pipeline complet à 5 étapes avec `validate_projection()` inséré entre mapping et `decide_publication()` (AR10). Seules les projections autorisées par l'étape 4 sont publiées. Le résultat de publication est enregistré dans `publication_decision.discovery_published`. Aucun court-circuit : le pipeline produit toujours une `PublicationDecision` complète, même en cas d'invalidité HA (AR10).

**FRs couverts :** FR26, FR27, FR28, FR29, FR30 (Feature 5 — Publication MQTT)

**ARs clés :** AR10 (insertion `validate_projection()` dans sync handler — pipeline ne court-circuite jamais)

**NFRs directement adressés :** NFR2 (0 publication sans validation HA positive — gate effective ici), NFR3 (100% résultat explicite — la publication s'ajoute au diagnostic)

**Invariants à porter en stories :**
- Le pipeline ne court-circuite jamais (AR10) : même si l'étape 3 ou 4 est bloquante, la `PublicationDecision(should_publish=False)` est explicite
- Le résultat de publication technique (`discovery_published`) est séparé de la décision produit (`should_publish`)
- Un échec d'infrastructure en étape 5 ne modifie pas la cause principale canonique des étapes amont (FR30)

---

### Epic 6 — Le diagnostic est explicable et actionnable pour chaque équipement

**Valeur utilisateur :** L'utilisateur voit, pour chaque équipement, une seule cause principale canonique ordonnée par pipeline, ordonnée de manière déterministe par l'étape qui a effectivement bloqué. Lorsqu'une remédiation existe, une action est proposée. Lorsqu'aucune action utilisateur n'est possible, le système l'exprime explicitement. Le contrat 4D existant est préservé, enrichi par ajout pur. La valeur du cycle entier devient visible ici : le passage de l'opacité à la compréhension actionnable.

**Résultat observable :** `_build_traceability()` est enrichi par ajout pur du sous-bloc `projection_validity` (AR11). Le diagnostic expose l'étape de pipeline atteinte, la cause principale canonique unique, `cause_label` toujours renseigné, `cause_action` uniquement si une remédiation utilisateur existe. Le contrat 4D est rétrocompatible. Chaque enrichissement est testé contre le corpus de non-régression posé en Epic 4.

**FRs couverts :** FR31, FR32, FR33, FR34, FR35 (Feature 6 — Diagnostic explicable et actionnable)

**ARs clés :** AR11 (diagnostic étendu — `projection_validity` ajouté en enrichissement pur, P7), AR8 + AR9 (reason_codes classe 2 et 3 alimentent `cause_mapping.py`)

**NFRs directement adressés :** NFR3 (100% résultat explicite — le diagnostic est la surface utilisateur), NFR7 (contrat 4D rétrocompatible — enrichi, jamais cassé), NFR12 (schéma diagnostic stable sur le corpus de non-régression)

**Invariants à porter en stories :**
- Enrichissement additif uniquement (AR11) : aucun champ existant supprimé, renommé ou déplacé
- `cause_action` non renseigné lorsqu'aucune remédiation utilisateur n'existe (FR32/FR33 — pas de fausse promesse)
- Contrat 4D strict : backend calcule, frontend affiche sans réinterpréter
- Toute story sur ce diagnostic passe le corpus de non-régression V1.1 + le corpus de non-régression du cycle

**Note UX :** Les stories impactant la présentation de la cause principale, de `cause_label`, de `cause_action` ou de l'étape de pipeline visible requièrent un artefact visuel prescriptif et un gate terrain avant done.

---

### Epic 7 — L'actionnabilite devient une capacite produit reelle par ouverture gouvernee du perimetre HA

**Valeur utilisateur :** L'utilisateur ne voit une action que lorsqu'elle repose sur une surface produit reellement ouverte, supportee et testee. Le diagnostic cesse de promettre "quoi faire" au-dela du produit reellement disponible.

**Résultat observable :** Le contrat 4D est enrichi de facon additive avec `projection_validity` pour rendre visible la realite structurelle. Une premiere vague d'ouverture HA est bornee, rendue validable, puis ouverte sous FR40 / NFR10 dans le meme increment. Les CTA utilisateur ne reapparaissent que sur des surfaces reellement disponibles.

**FRs couverts :** FR34 (visibilite `projection_validity`), FR39, FR40, FR42, avec re-usage borne de FR32 / FR33 sur les surfaces reellement ouvertes

**ARs clés :** AR6 (3 etats `connu -> validable -> ouvert`), AR11 (enrichissement additif), AR13 (ouverture de `PRODUCT_SCOPE` dans le meme increment)

**NFRs directement adressés :** NFR5 (composants ouverts = contraintes satisfaites), NFR10 (ouverture = meme increment + tests), NFR12 (schema diagnostic stable)

**Invariants à porter en stories :**
- aucune story ne modifie `PRODUCT_SCOPE` sans preuves FR40 dans le meme increment
- `projection_validity` est expose par ajout pur, sans regression du contrat 4D
- toute action exposee doit etre traçable jusqu'a une surface produit reelle et testee
- toute story touchant `cause_action` repasse par le gate terrain `no faux CTA`

---

### Epic 8 — Le dispatch et la publication deviennent registry-driven sans changer le comportement ouvert

**Valeur utilisateur :** Le produit peut continuer a evoluer vers de nouveaux types HA sans re-casser les surfaces deja ouvertes. L'utilisateur ne voit pas de regression fonctionnelle pendant que le moteur gagne en extensibilite.

**Résultat observable :** Le dispatch des mappers, la table de publication et la boucle sync deviennent registry-driven avec parite comportementale stricte sur les types deja ouverts. Un golden-file de reference verrouille toute regression avant l'ouverture des vagues suivantes.

**FRs couverts :** FR15, FR26, FR27, FR41, FR45

**ARs clés :** AR1, AR3, AR10, AR13

**NFRs directement adressés :** NFR1, NFR10, NFR11, NFR12

**Invariants à porter en stories :**
- aucune story n'introduit de nouveau type publie cote HA ;
- aucune story ne modifie `PRODUCT_SCOPE` ;
- toute modification de dispatch est gardee par le golden-file de reference ;
- le comportement sur `light`, `cover`, `switch` reste strictement identique.

---

### Epic 9 — La vague 1 ouvre reellement `sensor`, `binary_sensor` et `button`, avec degradation elegante terminale

**Valeur utilisateur :** L'utilisateur retrouve enfin dans Home Assistant des capteurs simples, des capteurs binaires et des actions ponctuelles qui etaient jusque-la connues du moteur mais non publiees reellement.

**Résultat observable :** `sensor`, `binary_sensor` et `button` sont mappes, valides, publies et traces de bout en bout. La regle de degradation elegante §11 est enfin cablee par `FallbackMapper`, et les CTA restent limites aux surfaces reellement ouvertes.

**FRs couverts :** FR11, FR16, FR26, FR32, FR39, FR40, FR42

**ARs clés :** AR3, AR4, AR11, AR13

**NFRs directement adressés :** NFR2, NFR5, NFR10, NFR11, NFR12

**Invariants à porter en stories :**
- aucune story n'introduit de type hors vague 1 ;
- `button` est la seule extension de `PRODUCT_SCOPE` de cet epic et reste gouvernee par FR40 / NFR10 ;
- le `FallbackMapper` n'ouvre aucun type nouveau, il ne s'appuie que sur des types deja ouverts ;
- la regle Epic 6 `no faux CTA` reste verrouillee sur toute la vague.

---

### Epic 10 — La compatibilite minimale Homebridge utile devient une vague HA gouvernee et traçable

**Valeur utilisateur :** L'utilisateur retrouve dans Home Assistant, de facon progressive et explicable, les usages Jeedom deja prouves via Homebridge/HomeKit, sans ouvrir de perimetre annexe ni perdre la gouvernance stricte du moteur.

**Résultat observable :** Un prefixe d'inventaire fige le perimetre Homebridge utile vise, puis la vague suivante ouvre uniquement les composants HA effectivement necessaires. La priorisation ne part plus d'un type HA arbitraire mais du delta reel Homebridge -> HA deja audite.

**FRs couverts :** FR11, FR16, FR26, FR31, FR39, FR40, FR42, avec reutilisation borne de FR32 / FR33 uniquement lorsqu'une remediation reelle existe

**ARs clés :** AR3, AR4, AR6, AR11, AR13

**NFRs directement adressés :** NFR2, NFR5, NFR10, NFR11, NFR12

**Invariants à porter en stories :**
- `ha-projection-reference.md` reste la source-of-truth des contraintes HA ; Homebridge ne sert qu'a prioriser la vague ;
- aucune plateforme annexe (`camera`, `samsung`, `alexa`, `gsh`, etc.) n'entre dans `pe-epic-10` ;
- toute ouverture de type dans `PRODUCT_SCOPE` passe dans le meme increment avec ses preuves FR40 / NFR10 ;
- la parite visee se lit en familles d'usage et exemples representatifs, pas en dump exhaustif non gouverne ;
- aucune equivalence UX metier sensible (`presence`, composites complexes, etc.) n'est ouverte cosmetiquement sans intention produit explicite.

### Epic 11 — L'énergie et le routage solaire deviennent lisibles dans Home Assistant via une restitution discovery gouvernée

**Valeur utilisateur :** L'utilisateur retrouve dans Home Assistant les équipements de pilotage solaire déjà présents dans Jeedom (MSunPV/RouteurSolaire, chauffe-eau), pour un dashboard énergie famille, sans ouvrir de nouveau type HA ni contourner le moteur.

**Résultat observable :** Les commandes info des équipements énergie/routage (eq553, eq554) sont projetées en `sensor` / `binary_sensor` via le pipeline existant. La priorisation suit le besoin réel (P1 MSunPV, P2 chauffe-eau), pas un type arbitraire.

**FRs couverts :** FR7, FR11, FR16, FR26, FR31, FR39, FR40 (réutilisation du pipeline existant — aucun type nouveau)

**ARs clés :** AR4, AR6, AR13

**NFRs directement adressés :** NFR2, NFR5, NFR10

**Invariants à porter en stories :**
- `sensor`, `binary_sensor`, `button`, `switch` sont déjà dans `PRODUCT_SCOPE` : pe-epic-11 n'ouvre aucun type nouveau ;
- la restitution est en lecture seule (discovery) ; la valeur runtime relève de pe-epic-12 et n'est pas un défaut de cet epic ;
- la dépublication d'un équipement multi-sensor doit nettoyer tous les topics secondaires (cf. Story 11.1.bis) ;
- l'inventaire cible reste borné par `backlog-icebox.md §3` et `§4` (IQ EV eq583 / pilotage priorisation eq628) ; aucune ouverture de l'intégration Enphase native HA (hors scope jeedom2ha) ;
- Story 11.3 (IQ EV + pilotage priorisation) mêle des types : ses `sensor`/`binary_sensor` sont alimentés par la vague 1 (pe-epic-12 / 12.1), ses états actionnables `switch`/`button` dépendent de la vague 2 (pe-epic-12 / 12.2) — 11.3 n'est créée/lancée qu'une fois 12.2 disponible.

### Epic 12 — Les entités publiées portent leurs valeurs réelles : restitution d'état runtime Jeedom → Home Assistant

**Valeur utilisateur :** L'utilisateur voit dans Home Assistant les valeurs réelles de ses entités (et non « inconnu ») : un capteur publié affiche sa mesure, un binary_sensor son état, mis à jour quand Jeedom change.

**Résultat observable :** Pour les types de la vague 1 (`sensor`, `binary_sensor`), chaque entité publiée en discovery reçoit un état initial puis des mises à jour event-driven sur son `state_topic`. Le diagnostic distingue « publié sans valeur » de « publié et alimenté ».

**FRs couverts :** FR46, FR47, FR48, FR49, FR50

**ARs clés :** à cadrer au démarrage de l'epic (chemin de valeur : callback PHP, `sync/state.py`, route daemon) — additif au contrat des 5 étapes, sans le modifier.

**NFRs directement adressés :** NFR6, NFR13

**Invariants à porter en stories :**
- la restitution n'alimente que des `state_topic` déjà déclarés par la publication discovery (cohérence state ⊆ discovery) ;
- event-driven, sans source de vérité concurrente à Jeedom (NFR6/NFR13) ;
- vague 1 = `sensor` + `binary_sensor` ; les domaines actionnables (`switch`, `climate`, …) sont des vagues ultérieures gouvernées ;
- gate terrain de clôture = les capteurs eq553 (« tension réseau ») ne sont plus en état `unknown` sur la box réelle.

### Epic 13 — Energie HA exploitable : statistiques, prises mesureuses et auto-decouverte W/kWh

**Valeur utilisateur :** L'utilisateur peut exploiter dans Home Assistant les puissances et energies deja presentes dans Jeedom pour construire un dashboard Energie utile : suivi des gros consommateurs, integration Riemann cote HA si necessaire, et conservation des entites actionnables existantes.

**Résultat observable :** Les sensors power/energy publies portent les metadonnees statistiques HA attendues (`device_class`, `unit_of_measurement`, `state_class`). Les commandes numeriques W/Wh/kWh fiables peuvent etre publiees meme sans `generic_type`. Les prises mesureuses gardent leur switch primaire historique et exposent leurs mesures W/kWh en sensors secondaires. La documentation et les versions refletent le comportement reel.

**Source de décision :** `sprint-change-proposal-2026-06-30-energy-dashboard-ha.md` approuve le 2026-06-30.

**Stories prévues :**

- Story 13.1 — HA Energy metadata pour sensors power/energy.
- Story 13.2 — Auto-decouverte par unite W/Wh/kWh hors MSunPV.
- Story 13.3 — Capteurs secondaires pour prises mesureuses commandables.
- Story 13.4 — Documentation, versions et handoff produit/terrain.

**Invariants à porter en stories :**
- pas de conversion W -> kWh dans jeedom2ha ; l'integration temporelle reste cote Home Assistant ;
- pas de modification Jeedom, pas de creation d'historique retroactif et pas de renommage d'entite primaire existante ;
- toute augmentation du nombre d'entites publiees doit conserver les `unique_id` historiques des entites primaires ;
- le futur mapping configurable / overrides manuels reste separe et devra etre renumerote/rebase avant usage.

---

## Epic 1 — Le pipeline canonique établit un contrat de décision déterministe — l'éligibilité est sa première étape formalisée

L'utilisateur peut s'appuyer sur un moteur de projection déterministe dont l'ordre d'évaluation est stable et testable. Le contrat global du pipeline à 5 étapes est formalisé (Feature 0). L'éligibilité est sa première étape formelle : tout équipement reçoit un résultat explicite avec cause catégorisée (Feature 1). La structure MappingResult à sous-blocs bornés est le contrat de transport de toutes les décisions du pipeline.

### Story 1.1 : Contrat du pipeline — MappingResult à sous-blocs bornés et ordre d'évaluation stable

En tant que mainteneur,
je veux que le MappingResult contienne trois sous-blocs strictement bornés (`mapping`, `projection_validity`, `publication_decision`) évalués dans un ordre stable et fixe,
afin que chaque étape soit développable et testable en isolation et que le diagnostic reçoive toujours une trace complète et non ambiguë.

**Acceptance Criteria :**

**Given** le type MappingResult est défini
**When** un équipement traverse le pipeline
**Then** le MappingResult contient toujours les trois sous-blocs : `mapping`, `projection_validity`, `publication_decision`
**And** chaque sous-bloc est écrit exclusivement par l'étape correspondante — aucune autre étape ne le modifie
**And** si une étape précédente a échoué, les sous-blocs suivants sont présents avec un statut explicite (`is_valid: None, reason_code: "skipped_no_mapping_candidate"`) — jamais absents

**Given** le pipeline évalue un équipement
**When** une étape bloque l'évaluation
**Then** le pipeline retient cette étape bloquante comme cause principale canonique
**And** l'évaluation s'arrête à cette étape mais les sous-blocs suivants sont remplis avec un statut skipped explicite

**Given** un jeu de test pour le contrat du pipeline
**When** le test exécute le pipeline deux fois avec des entrées identiques
**Then** la sortie (MappingResult, étape bloquante, cause principale) est identique aux deux passages (NFR1 — déterminisme)

**Dev notes :**
- AR1 : MappingResult 3 sous-blocs ; AR2 : aucun trou implicite — `is_valid: None` si skipped
- NFR1 consigné dès cette story via test de déterminisme sur corpus minimal
- `MappingCapabilities` : type d'entrée de `validate_projection()` — à définir et implémenter dans cette story (point ouvert D4 de l'architecture)
- FR1, FR2, FR3, FR5

---

### Story 1.2 : Étape 1 — L'éligibilité classe chaque équipement Jeedom dans une catégorie stable avant tout mapping

En tant qu'utilisateur,
je veux que le système détermine si chaque équipement est éligible avant tout tentative de mapping, en classant les causes d'inéligibilité dans des catégories distinctes et stables,
afin de savoir précisément quels équipements entrent dans le pipeline et pourquoi les autres n'y entrent pas.

**Acceptance Criteria :**

**Given** un équipement Jeedom satisfaisant toutes les règles de scope
**When** le pipeline évalue l'éligibilité
**Then** l'équipement est classé éligible et transmis à l'étape de mapping
**And** le résultat d'éligibilité porte `status: eligible`

**Given** un équipement exclu par les règles de scope utilisateur
**When** le pipeline évalue l'éligibilité
**Then** l'équipement est classé inéligible avec une cause de catégorie `excluded_*` (par équipement, plugin ou objet Jeedom)
**And** l'équipement n'entre pas dans l'étape de mapping

**Given** un équipement avec `is_enable=false` dans Jeedom
**When** le pipeline évalue l'éligibilité
**Then** l'équipement est classé inéligible avec reason_code `disabled_eqlogic`
**And** l'équipement n'entre pas dans l'étape de mapping

**Given** un équipement sans aucune commande
**When** le pipeline évalue l'éligibilité
**Then** l'équipement est classé inéligible avec reason_code `no_commands`

**Given** un équipement sans generic_type sur aucune de ses commandes
**When** le pipeline évalue l'éligibilité
**Then** l'équipement est classé inéligible avec reason_code `no_generic_type` (ou équivalent existant)
**And** ce cas est distinct d'un équipement éligible pour lequel aucun mapping ne peut être produit (FR8)

**Given** la suite de tests de l'étape 1
**When** les cas de test sont exécutés
**Then** il existe au moins un cas nominal (équipement éligible) et un cas d'échec (inéligible avec cause explicite) exécutables en isolation (NFR9)

**Dev notes :**
- FR6 : règles de scope = mécanisme de scope produit existant, inchangé
- FR8 : distinction explicite entre inéligible (étape 1) et éligible-mais-non-projetable (étapes 2 ou 3)
- FR9 : la taxonomie de catégories doit être stable — pas de chaînes de raison libres
- Ordre d'évaluation de l'éligibilité (fondation V1.1 à conserver) : exclu > désactivé > sans commandes > sans generic_type

---

### Story 1.3 : Diagnostic d'éligibilité — l'utilisateur lit l'étape 1 comme point de blocage avec cause catégorisée et action de scope applicable

En tant qu'utilisateur,
je veux voir, pour tout équipement bloqué à l'étape 1, l'étape de blocage explicitement identifiée et le motif d'exclusion canonique, avec une action de scope proposée lorsque mes propres réglages en sont la cause,
afin de pouvoir agir directement sur le bon levier sans avoir à deviner pourquoi l'équipement est absent de Home Assistant.

**Acceptance Criteria :**

**Given** un équipement inéligible à cause d'une exclusion de scope utilisateur
**When** l'utilisateur consulte le diagnostic
**Then** le diagnostic indique l'étape 1 comme étape de blocage
**And** le `cause_code` est `excluded_*` avec le type d'exclusion applicable
**And** un `cause_action` est fourni pointant vers le réglage de scope concerné

**Given** un équipement inéligible à cause de `is_enable=false`
**When** l'utilisateur consulte le diagnostic
**Then** le diagnostic indique l'étape 1 comme étape de blocage
**And** le `cause_label` indique « Équipement désactivé dans Jeedom »
**And** le `cause_action` propose d'activer l'équipement dans la page de configuration Jeedom

**Given** 100 % des équipements passés dans le pipeline
**When** le diagnostic est consulté
**Then** chaque équipement dispose d'un résultat de pipeline explicite — soit l'étape la plus avancée atteinte, soit l'étape bloquante (NFR3)
**And** aucun équipement ne produit un diagnostic vide ou ambigu

**Given** la suite de tests vérifiant FR4
**When** les tests s'exécutent
**Then** chaque équipement du corpus de test porte dans son MappingResult l'étape la plus avancée atteinte

**Dev notes :**
- FR4 : restitution de l'étape la plus avancée — doit être tracée dans le MappingResult dès cette story
- FR10 : `cause_action` présent si et seulement si l'exclusion relève d'un choix utilisateur
- NFR3 : gate d'acceptance — 100 % de couverture sur le corpus de test

---

## Epic 2 — Le moteur produit un candidat de mapping structuré sans présupposer la validité HA

Le mainteneur peut faire évoluer les règles de mapping sans modifier l'ordre canonique des étapes. Chaque équipement éligible reçoit un candidat de projection annoté (type HA cible, confiance, raison) dans un sous-bloc borné. Un échec de mapping est clairement distingué d'un refus ultérieur du pipeline — ce n'est pas la même cause, ce n'est pas le même diagnostic.

### Story 2.1 : Mapping candidat — le moteur produit un candidat de projection HA annoté avec niveau de confiance dans le sous-bloc mapping borné

En tant qu'utilisateur,
je veux que le système produise, pour chaque équipement éligible, un candidat de projection nommant le type d'entité HA cible et exprimant un niveau de confiance,
afin que chaque équipement qui atteint le pipeline reçoive une intention de mapping structurée et traçable — et non une simple heuristique opaque.

**Acceptance Criteria :**

**Given** un équipement éligible avec des generic_types non ambigus
**When** le pipeline applique l'étape de mapping
**Then** le sous-bloc `mapping` est rempli avec `ha_entity_type`, `confidence` (sure ou probable) et un `reason_code`
**And** les sous-blocs `projection_validity` et `publication_decision` sont présents mais skipped (AR2) avec statut explicite

**Given** le module de mapping
**When** le développeur modifie une règle de mapping
**Then** la modification est circonscrite au module mapping — aucune modification requise dans les modules éligibilité, validation ou publication (FR15 — séparation structurelle)
**And** l'ordre canonique des 5 étapes est inchangé

**Given** un cas de test nominal pour l'étape 2
**When** le test s'exécute en isolation (sans MQTT, sans runtime Jeedom)
**Then** le test passe et produit un MappingCandidate valide avec niveau de confiance

**Dev notes :**
- P2 : isolation des sous-blocs — mapping écrit uniquement dans son sous-bloc
- P3 : conventions de nommage reason_codes existants pour la classe 1 : `no_mapping`, `ambiguous_skipped`, `duplicate_generic_types`, etc.
- FR11, FR12, FR15

---

### Story 2.2 : Échec et ambiguïté de mapping — le moteur signale explicitement un mapping impossible ou ambigu, et les sous-blocs suivants reflètent le skip

En tant qu'utilisateur,
je veux voir, lorsque le système ne peut pas produire un mapping utilisable pour un équipement éligible, un motif d'échec de mapping clair et distinct de tout refus ultérieur du pipeline,
afin de comprendre que l'équipement a été reconnu par Jeedom mais que le système n'a pas pu déterminer quel type d'entité HA il devrait représenter.

**Acceptance Criteria :**

**Given** un équipement éligible avec des generic_types conflictuels (ex. LIGHT_ON + FLAP_UP)
**When** l'étape de mapping s'exécute
**Then** le sous-bloc `mapping` contient `confidence: ambiguous` et un `reason_code` de classe 1 (ex. `conflicting_generic_types`)
**And** le sous-bloc `projection_validity` est présent avec `is_valid: None` et `reason_code: "skipped_no_mapping_candidate"`
**And** le sous-bloc `publication_decision` est présent avec `should_publish: false` et `reason: "no_mapping"`

**Given** un équipement éligible où aucun generic_type ne produit un mapping connu
**When** l'étape de mapping s'exécute
**Then** le sous-bloc `mapping` contient un `reason_code` de classe 1 (ex. `no_mapping`)
**And** le diagnostic présente cette cause comme distincte d'un refus de validation HA (FR14)

**Given** un cas de test d'échec pour l'étape 2 (mapping ambigu ou absent)
**When** le test s'exécute en isolation
**Then** le test passe et vérifie que le reason_code de classe 1 correct est positionné dans le sous-bloc `mapping`
**And** les sous-blocs suivants sont présents avec statut skipped — pas de trou implicite (AR2)

**Dev notes :**
- FR13 / FR14 : le reason_code de classe 1 (mapping) doit être distinguable du reason_code de classe 2 (validité HA) dans le diagnostic
- AR2 : `projection_validity` et `publication_decision` présents mais skipped — jamais absents

---

## Epic 3 — Deux sous-capacités distinctes : la validation HA est obligatoire avant publication, et le registre gouverne l'ouverture des composants

L'utilisateur voit qu'un équipement est "compris par le moteur mais invalide côté HA". Le mainteneur peut modéliser les contraintes de tout composant HA dans un registre à 3 états et ouvrir un composant via un contrat de gouvernance vérifiable.

Les trois stories de cet epic correspondent aux trois sous-capacités demandées : registre HA, validation HA, gouvernance d'ouverture.

### Story 3.1 : Registre HA — le module validation/ définit les composants connus avec leurs contraintes en 3 états distincts

En tant que mainteneur,
je veux un module `validation/` physiquement séparé qui contient le registre statique des composants HA connus avec leurs contraintes structurelles, organisé selon les trois états distincts (connu / validable / ouvert),
afin de pouvoir faire évoluer le registre sans toucher aux modules mapping ou publication, et de ne jamais confondre les états du registre avec les étapes du pipeline.

**Acceptance Criteria :**

**Given** le module `resources/daemon/validation/ha_component_registry.py`
**When** il est importé
**Then** il exporte `HA_COMPONENT_REGISTRY` (dict des composants connus avec `required_fields` et `required_capabilities`) et `PRODUCT_SCOPE` (liste des composants ouverts)
**And** le module n'importe rien depuis `mapping/`, `discovery/` ni `transport/` (AR3 — séparation physique)

**Given** un composant présent dans `HA_COMPONENT_REGISTRY`
**When** son état est évalué
**Then** il est dans l'état `connu` — ses contraintes structurelles sont modélisées (required_fields + required_capabilities)
**And** l'état `connu` est distinct de `validable` (nécessite que `validate_projection()` aboutisse positivement sur des cas nominaux)
**And** l'état `validable` est distinct de `ouvert` (nécessite satisfaction simultanée des 3 conditions de FR40)

**Given** la valeur initiale de `PRODUCT_SCOPE`
**When** le cycle commence
**Then** `PRODUCT_SCOPE = ["light", "cover", "switch"]` (AR5, héritage V1.1)
**And** toute modification de `PRODUCT_SCOPE` sans satisfaire FR40 dans le même incrément est explicitement interdite par contrat documenté (AR6, AR13)

**Given** un test d'intégrité structurelle du registre
**When** le test s'exécute
**Then** chaque composant dans `PRODUCT_SCOPE` est également dans `HA_COMPONENT_REGISTRY`
**And** pour chaque composant dans `HA_COMPONENT_REGISTRY`, au moins un `required_field` ou une `required_capability` est définie

**Dev notes :**
- AR3 : dépendances strictes — `validation/` importe uniquement depuis `models/`
- AR6 : les 3 états sont des propriétés distinctes non confondues avec les étapes du pipeline — un composant peut être `connu` sans qu'aucun équipement ait encore passé l'étape 3
- AR13 : toute modification future de `PRODUCT_SCOPE` exige les tests FR40 dans le même incrément
- FR36, FR37

---

### Story 3.2 : Validation HA — la fonction pure validate_projection() vérifie que le candidat de mapping peut produire un payload structurellement valide pour le composant HA cible

En tant qu'utilisateur,
je veux que le système vérifie, avant toute publication, que le candidat de mapping d'un équipement satisfait les contraintes structurelles du composant HA cible,
afin de voir clairement quand un équipement a été compris par le moteur mais ne peut pas être projeté parce que la projection HA serait structurellement invalide — et non parce que le mapping a échoué.

**Acceptance Criteria :**

**Given** un équipement mappé comme `light` avec `has_command: true` (commandes ON/OFF présentes)
**When** `validate_projection("light", capabilities)` est appelée
**Then** elle retourne `ProjectionValidity(is_valid=True)`
**And** le sous-bloc `projection_validity` dans le MappingResult est rempli avec `is_valid: True`

**Given** un équipement mappé comme `light` sans commande action (`has_command: false`)
**When** `validate_projection("light", capabilities)` est appelée
**Then** elle retourne `ProjectionValidity(is_valid=False, reason_code="ha_missing_command_topic", missing_capabilities=["has_command"])`
**And** aucune publication ne peut suivre (NFR2)

**Given** un équipement mappé comme `cover` sans commande action (cover read-only valide côté HA per architecture)
**When** `validate_projection("cover", capabilities)` est appelée
**Then** elle retourne `ProjectionValidity(is_valid=True)` — le cover en lecture seule est structurellement valide

**Given** un équipement mappé vers un type de composant absent de `HA_COMPONENT_REGISTRY`
**When** `validate_projection(type_inconnu, capabilities)` est appelée
**Then** elle retourne `ProjectionValidity(is_valid=False, reason_code="ha_component_unknown")`

**Given** la suite de tests de l'étape 3
**When** les tests s'exécutent en isolation (sans MQTT, sans Jeedom, sans daemon)
**Then** il existe au moins un cas nominal (projection valide) et un cas d'échec (projection invalide avec reason_code spécifique) pour chaque type de composant ouvert (NFR9)

**Dev notes :**
- AR7 : fonction pure — signature `validate_projection(ha_entity_type: str, capabilities: MappingCapabilities) → ProjectionValidity`
- AR8 : nouveaux reason_codes classe 2 : `ha_missing_command_topic`, `ha_missing_state_topic`, `ha_missing_required_option`, `ha_component_unknown`
- P4 : accès au registre uniquement via import depuis `validation/ha_component_registry.py`
- NFR2 : `is_valid=False` → `should_publish=False` garanti par le contrat d'orchestration (Epic 5)
- FR16, FR17, FR18, FR19, FR20

---

### Story 3.3 : Gouvernance d'ouverture — un composant validable peut être ajouté à PRODUCT_SCOPE si et seulement si les 3 conditions de FR40 sont satisfaites dans le même incrément

En tant que mainteneur,
je veux pouvoir ajouter un composant connu à `PRODUCT_SCOPE` en démontrant dans le même incrément que ses contraintes sont modélisées, que `validate_projection()` aboutit positivement sur des cas nominaux représentatifs et que le contrat 4D n'est pas régressé,
afin que le périmètre du moteur s'élargisse via des ajouts gouvernés, et non via des modifications arbitraires de liste.

**Acceptance Criteria :**

**Given** un composant connu dans `HA_COMPONENT_REGISTRY` (ex. `sensor` ou `binary_sensor`) que je veux ouvrir
**When** je propose son ajout à `PRODUCT_SCOPE`
**Then** la PR ou l'incrément doit fournir simultanément : (1) l'entrée dans `HA_COMPONENT_REGISTRY` avec `required_fields` et `required_capabilities` définis, (2) au moins un cas nominal et un cas d'échec pour `validate_projection()` avec ce type, (3) un test de non-régression sur le contrat 4D qui passe (FR40, AR13)

**Given** le type `sensor` ajouté à `PRODUCT_SCOPE` (exemple d'ajout gouverné)
**When** les conditions de gouvernance sont vérifiées
**Then** `validate_projection("sensor", caps_with_state)` retourne `is_valid=True`
**And** `validate_projection("sensor", caps_without_state)` retourne `is_valid=False, reason_code="ha_missing_state_topic"`
**And** les tests de non-régression existants sur `light`, `cover`, `switch` continuent de passer (NFR10, NFR11)

**Given** une tentative d'ajout à `PRODUCT_SCOPE` sans les tests requis
**When** la revue de code ou la CI s'exécute
**Then** l'ajout est rejeté — le contrat de gouvernance FR40 est documenté comme acceptance criterion obligatoire dans le registre

**Dev notes :**
- AR6 : état `ouvert` = `validable` + FR40 satisfait dans le même incrément
- AR13 : NFR10 comme acceptance criterion obligatoire — toute story future ajoutant à `PRODUCT_SCOPE` doit reproduire ce pattern
- FR38 : le registre ne doit pas devenir une frontière arbitraire — le mécanisme d'ouverture doit rester léger et documenté
- FR39, FR40

---

## Epic 4 — La décision de publication est explicite et le contrat de testabilité/rétrocompatibilité est garanti

L'utilisateur distingue deux causes distinctes de non-publication après une projection structurellement valide : politique produit (`low_confidence`) ou gouvernance d'ouverture (`ha_component_not_in_product_scope`). La migration des reason_codes est additive. Le corpus de non-régression des 5 étapes est posé et constitue la gate de référence pour les Epics 5 et 6.

### Story 4.1 : Étape 4 — decide_publication() arbitre la publication à partir de la projection validée, de la politique de confiance et du PRODUCT_SCOPE

En tant qu'utilisateur,
je veux que le système prenne une décision de publication uniquement une fois la projection structurellement validée, en s'appuyant sur la politique de confiance et le PRODUCT_SCOPE courant, avec un motif toujours explicite,
afin de savoir que la décision de publication est distincte de la validation HA et reflète une politique produit délibérée.

**Acceptance Criteria :**

**Given** un équipement avec `projection_validity.is_valid=True`, confiance `sure` et composant dans `PRODUCT_SCOPE`
**When** `decide_publication()` s'exécute
**Then** elle retourne `PublicationDecision(should_publish=True, reason="sure")`

**Given** un équipement avec `projection_validity.is_valid=True`, confiance `probable` et politique `sure_only`
**When** `decide_publication()` s'exécute
**Then** elle retourne `PublicationDecision(should_publish=False, reason="low_confidence")`

**Given** un équipement avec `projection_validity.is_valid=True`, confiance `sure`, mais composant NON dans `PRODUCT_SCOPE`
**When** `decide_publication()` s'exécute
**Then** elle retourne `PublicationDecision(should_publish=False, reason="ha_component_not_in_product_scope")`

**Given** un équipement avec `projection_validity.is_valid=False`
**When** `decide_publication()` est appelée
**Then** elle retourne `PublicationDecision(should_publish=False)` avec le motif hérité de l'étape amont
**And** `decide_publication()` NE réévalue PAS les contraintes structurelles HA (AR9 — l'étape 4 ne revalide pas)

**Given** tout chemin de code à travers `decide_publication()`
**When** la fonction retourne
**Then** `PublicationDecision.reason` est toujours non-null (P5 — motif toujours explicite)

**Dev notes :**
- AR9 : contrat formel étape 4 — `projection_validity.is_valid` consommé comme fait établi, non réévalué
- AR12 : overrides avancés (FR25) post-MVP — aucun code dans ce cycle
- `decide_publication()` doit accepter `ProjectionValidity` comme input (implicite dans D7 de l'architecture)
- FR21, FR22, FR23

---

### Story 4.2 : Diagnostic de la décision — l'utilisateur distingue un refus de politique produit d'un refus de gouvernance d'ouverture

En tant qu'utilisateur,
je veux voir, lorsque le système décide de ne pas publier un équipement dont la projection était structurellement valide, si c'est à cause de la politique de confiance (mon propre réglage) ou parce que le type de composant n'est pas encore ouvert dans ce cycle,
afin d'agir sur le bon levier — ajuster ma politique de confiance ou attendre l'ouverture du composant — sans confondre les deux causes.

**Acceptance Criteria :**

**Given** un équipement bloqué par `low_confidence` (étape 4, filtre de politique)
**When** l'utilisateur consulte le diagnostic
**Then** `cause_code` est `low_confidence`
**And** `cause_label` indique « Confiance insuffisante pour la politique active »
**And** `cause_action` pointe vers le réglage de politique de confiance

**Given** un équipement bloqué par `ha_component_not_in_product_scope` (étape 4, gouvernance)
**When** l'utilisateur consulte le diagnostic
**Then** `cause_code` est `not_in_product_scope`
**And** `cause_label` indique « Type d'entité non ouvert dans ce cycle »
**And** `cause_action` est null ou indique explicitement qu'aucune action utilisateur directe n'est disponible dans ce cycle (FR33)

**Given** les deux types de refus d'étape 4 présents simultanément dans le même diagnostic
**When** l'utilisateur les lit
**Then** les deux refus produisent des `cause_label` visuellement et sémantiquement distincts — impossibles à confondre (FR24)

**Dev notes :**
- AR9 : deux raisons distinctes → deux `cause_label` distincts
- Mise à jour de `cause_mapping.py` pour les nouveaux reason_codes `low_confidence` et `ha_component_not_in_product_scope`
- Note UX : si cette story modifie la surface diagnostic sur une zone critique, elle requiert un artefact visuel prescriptif et un gate terrain avant done
- FR24

---

### Story 4.3 : Migration additive des reason_codes — les codes de classe 2 et 3 s'ajoutent sans régression sur les codes existants ni sur le contrat 4D

En tant que mainteneur,
je veux que les cinq nouveaux reason_codes (`ha_missing_command_topic`, `ha_missing_state_topic`, `ha_missing_required_option`, `ha_component_unknown`, `ha_component_not_in_product_scope`) soient ajoutés au catalogue sans renommer, supprimer ni inverser aucun code existant, et que le contrat 4D reste rétrocompatible à 100 %,
afin que les consommateurs du contrat de diagnostic existant (tests V1.1, systèmes en aval) ne soient pas cassés par le cycle.

**Acceptance Criteria :**

**Given** le catalogue de reason_codes existants (baseline V1.1)
**When** les nouveaux reason_codes sont ajoutés
**Then** tout reason_code existant conserve son nom exact, sa signification et sa direction (NFR8)
**And** le corpus de non-régression V1.1 passe sans modification

**Given** chaque nouveau reason_code de classe 2 (`ha_missing_*`)
**When** il traverse `reason_code_to_cause()` dans `cause_mapping.py`
**Then** il produit un `cause_code` non-null, un `cause_label` non-null, et un `cause_action` qui est soit une chaîne d'action valide, soit explicitement null (FR32)

**Given** le reason_code de classe 3 (`ha_component_not_in_product_scope`)
**When** il traverse `reason_code_to_cause()`
**Then** il produit `cause_code: "not_in_product_scope"` et un `cause_label` non-null

**Given** le schéma de diagnostic (`reason_code`, `cause_code`, `cause_label`, `cause_action`, étape de pipeline, statut)
**When** un nouveau reason_code est ajouté
**Then** les champs du schéma restent identiques en nom et en type — seules de nouvelles valeurs sont introduites (NFR7, NFR12, FR44)

**Dev notes :**
- AR8 : 5 nouveaux codes additifs — aucun renommage destructif
- `cause_mapping.py` est le seul fichier où la traduction `reason_code → (cause_code, cause_label, cause_action)` est autorisée
- NFR8 : vérifiable par diff du catalogue + exécution du corpus V1.1
- FR43, FR44, FR45

---

### Story 4.4 : Suite de tests de non-régression des 5 étapes — le mainteneur peut tester chaque étape du pipeline en isolation

En tant que mainteneur,
je veux une suite de tests couvrant les cinq étapes du pipeline avec au moins un cas nominal et un cas d'échec par étape, exécutable en isolation sans MQTT, Jeedom ni daemon,
afin de pouvoir faire évoluer n'importe quelle étape en sachant que le corpus de non-régression détectera toute régression.

**Acceptance Criteria :**

**Given** la suite de tests à la fin de cet epic
**When** elle est exécutée
**Then** il existe au moins un cas nominal et un cas d'échec pour chacune des 5 étapes du pipeline (NFR9)
**And** tous les tests s'exécutent sans MQTT, runtime Jeedom ni daemon (isolation)
**And** la suite complète passe

**Given** le corpus de non-régression V1.1
**When** il est exécuté après tous les changements de l'Epic 4
**Then** il passe sans modification — le contrat 4D est intact (NFR11)

**Given** la validation de schéma sur la sortie de diagnostic
**When** le corpus de tests s'exécute
**Then** 100 % des cas de test produisent un diagnostic avec les champs canoniques stables (`reason_code`, `cause_code`, `cause_label`, `cause_action`, étape de pipeline, statut) — hors ajouts additifs documentés (NFR12, FR44)

**Given** une story future qui ouvre un nouveau composant HA (ajout à `PRODUCT_SCOPE`)
**When** elle est revue
**Then** elle doit inclure dans le même incrément : un cas nominal, un cas d'échec et un test de non-régression 4D — ce corpus est la gate obligatoire (FR42, NFR10)

**Dev notes :**
- FR41 : isolation des tests — chaque étape testable sans la pile complète
- FR45 : toute évolution future doit passer ce corpus avant acceptation (NFR11)
- Ce corpus est la gate de référence pour les Epics 5 et 6

---

## Epic 5 — Les projections autorisées sont publiées vers Home Assistant avec un résultat technique traçable

Les projections autorisées par l'étape 4 sont publiées vers Home Assistant. Un échec d'infrastructure est distingué d'une décision produit. La cause principale canonique des étapes amont n'est jamais masquée par un incident technique.

### Story 5.1 : Orchestration des 5 étapes — le sync handler enchaîne éligibilité → mapping → validation HA → décision → publication sans court-circuit

En tant qu'utilisateur,
je veux que l'opération de synchronisation exécute les cinq étapes du pipeline en séquence pour chaque équipement éligible, avec `validate_projection()` appelée entre le mapping et `decide_publication()`, de sorte qu'aucune publication ne puisse contourner la validation structurelle HA,
afin d'avoir la certitude que chaque équipement apparaissant dans Home Assistant a effectivement passé les 5 étapes du pipeline.

**Acceptance Criteria :**

**Given** un équipement éligible avec un mapping valide et une projection HA valide
**When** le sync handler s'exécute
**Then** l'équipement complète les 5 étapes dans l'ordre
**And** l'équipement est publié vers Home Assistant via MQTT

**Given** un équipement pour lequel `validate_projection()` retourne `is_valid=False`
**When** le sync handler s'exécute
**Then** `decide_publication()` est malgré tout appelée (aucun court-circuit — AR10)
**And** `decide_publication()` retourne `should_publish=False`
**And** l'équipement n'est PAS publié en MQTT (NFR2)
**And** le MappingResult contient une trace complète sur ses 3 sous-blocs canoniques (`mapping`, `projection_validity`, `publication_decision`) — le pipeline a 5 étapes, mais le MappingResult n'en porte que 3 sous-blocs

**Given** 100 % des équipements évalués dans une opération de sync
**When** chaque équipement complète le pipeline
**Then** chaque équipement dispose d'un MappingResult avec tous les sous-blocs remplis (valeur explicite ou skip explicite) — aucun trou implicite (AR2, NFR3)

**Given** un test d'intégration du pipeline avec un équipement sans commande action mappé comme `light`
**When** la sync s'exécute
**Then** `reason_code = ha_missing_command_topic` apparaît dans le diagnostic
**And** `publication_decision.should_publish = False`

**Dev notes :**
- AR10 : insertion de `validate_projection()` dans `_do_handle_action_sync()` entre `map()` et `decide_publication()`
- Flux cible : `assess_all → [eligible] map → validate_projection → decide_publication → publish`
- Le pipeline ne court-circuite jamais — même un équipement invalide côté HA produit une `PublicationDecision` explicite
- FR26

---

### Story 5.2 : Résultat de publication traçable — le résultat technique est enregistré séparément de la décision produit et ne masque pas la cause principale canonique

En tant qu'utilisateur,
je veux distinguer un échec d'infrastructure (broker MQTT indisponible) d'une décision produit (le moteur a décidé de ne pas projeter cet équipement), de sorte qu'un incident technique à l'étape 5 ne cache pas la cause principale canonique établie par les étapes amont,
afin que le diagnostic me montre la vraie raison de la décision — et non le symptôme d'un problème d'infrastructure transitoire.

**Acceptance Criteria :**

**Given** un équipement avec `publication_decision.should_publish=True` et le broker MQTT indisponible
**When** la tentative de publication échoue
**Then** l'échec est enregistré avec `reason_code: discovery_publish_failed` (infrastructure — classe 4)
**And** la cause principale canonique reste la raison de décision amont (`should_publish`, `reason`) — non écrasée (FR30)
**And** le diagnostic montre `publication_decision.discovery_published=False` comme champ séparé de la raison de décision

**Given** un équipement avec `publication_decision.should_publish=False`
**When** la publication est explicitement ignorée
**Then** le diagnostic reflète fidèlement que le contournement est une décision produit — et non un échec d'infrastructure (FR28)

**Given** le sous-bloc `publication_decision`
**When** il est lu par la couche de diagnostic
**Then** `should_publish` (décision produit) et `discovery_published` (résultat technique) sont deux champs distincts tous deux présents (FR27)

**Dev notes :**
- FR27 / FR29 / FR30 : séparation décision produit vs résultat technique — contrat de cette story
- Reason_codes de classe 4 : `discovery_publish_failed`, `local_availability_publish_failed` — existants, à intégrer dans le sous-bloc `publication_decision`
- P5 : `reason` toujours non-null dans `PublicationDecision`

---

## Epic 6 — Le diagnostic est explicable et actionnable pour chaque équipement

L'utilisateur voit, pour chaque équipement, une seule cause principale canonique ordonnée par pipeline. Lorsqu'une remédiation existe, une action est proposée. Lorsqu'aucune action n'est possible, le système le dit. Le contrat 4D est préservé par enrichissement pur. C'est ici que la valeur du cycle devient visible : le passage de l'opacité à la compréhension actionnable.

### Story 6.1 : Diagnostic par étape de pipeline — l'utilisateur consulte pour chaque équipement l'étape de blocage et la cause principale canonique unique, ordonnée par pipeline

En tant qu'utilisateur,
je veux voir, pour chaque équipement, l'étape de pipeline la plus avancée atteinte et la cause principale canonique unique lorsque le pipeline a été bloqué, toujours ordonnée par l'étape qui a effectivement bloqué,
afin de savoir exactement où regarder et ce qu'il s'est passé — un équipement, une cause, une étape, une réponse.

**Acceptance Criteria :**

**Given** un équipement bloqué à l'étape 1 (inéligibilité)
**When** l'utilisateur lit le diagnostic
**Then** l'étape de blocage est « Étape 1 — Éligibilité »
**And** seule la cause de l'étape 1 est exposée comme cause principale — aucune cause d'étape aval n'est surfacée (FR3, FR35)

**Given** un équipement bloqué à l'étape 2 (échec de mapping)
**When** l'utilisateur lit le diagnostic
**Then** l'étape de blocage est « Étape 2 — Mapping »
**And** seule la cause de l'étape 2 est la cause principale — les problèmes potentiels d'étapes 3 ou 4 ne sont pas exposés simultanément

**Given** un équipement bloqué à l'étape 3 (invalidité HA)
**When** l'utilisateur lit le diagnostic
**Then** l'étape de blocage est « Étape 3 — Validation HA »
**And** la cause est `ha_missing_*` ou `ha_component_unknown` — distincte d'un échec de mapping

**Given** un équipement ayant complété les 5 étapes avec succès
**When** l'utilisateur lit le diagnostic
**Then** l'étape montrée est « Étape 5 — Publié »
**And** aucune cause de blocage n'est affichée (FR31, FR4)

**Given** le diagnostic complet sur tous les équipements d'une synchronisation
**When** l'utilisateur parcourt la vue globale
**Then** chaque équipement affiche une seule cause principale (NFR4)
**And** aucun équipement n'a un champ de cause vide ou contradictoire

**Dev notes :**
- FR35 : cause principale unique — l'ordre stable du pipeline le garantit (NFR4)
- FR3 / FR4 : cause principale = étape qui a bloqué ; étape la plus avancée = aucun blocage
- Le diagnostic lit les sous-blocs du MappingResult — il restitue, il n'interprète pas

---

### Story 6.2 : Enrichissement additif du contrat 4D — projection_validity est ajouté comme sous-bloc pur sans modifier les champs existants

En tant que mainteneur,
je veux que le sous-bloc `projection_validity` soit ajouté dans `_build_traceability()` par enrichissement pur — aucun champ existant supprimé, renommé ni déplacé — de sorte que les consommateurs V1.1 du contrat 4D continuent de fonctionner sans modification,
afin que le cycle apporte de nouvelles capacités de diagnostic sans casser la rétrocompatibilité.

**Acceptance Criteria :**

**Given** la sortie de diagnostic d'une opération de sync
**When** elle est comparée au schéma baseline V1.1
**Then** tous les champs existants sont présents avec les mêmes noms, types et sémantiques (NFR7)
**And** le corpus de non-régression V1.1 passe sans modification

**Given** la sortie de diagnostic enrichie pour un équipement ayant passé l'étape 3
**When** elle est inspectée
**Then** un sous-bloc `projection_validity` est présent avec `is_valid`, `missing_fields`, `missing_capabilities`, `reason_code` (AR11)

**Given** la sortie de diagnostic enrichie pour un équipement n'ayant pas atteint l'étape 3 (mapping échoué)
**When** elle est inspectée
**Then** le sous-bloc `projection_validity` est présent avec `is_valid: null` et `reason_code: "skipped_no_mapping_candidate"` — il n'est pas absent (AR2, P7)

**Given** un test de diff de schéma
**When** il est exécuté contre le baseline V1.1 et la sortie enrichie
**Then** le diff montre uniquement des champs additifs — aucune suppression, aucun renommage (NFR12, FR44)

**Dev notes :**
- AR11 : `_build_traceability()` enrichit uniquement par ajout — P7
- NFR12 : schéma stable sur 100 % des tests de cohérence hors ajouts additifs documentés
- Le sous-bloc `projection_validity` est toujours présent (même si `is_valid: null`) — garantit la cohérence du schéma
- FR34
- Execution note (correct-course 2026-04-21) : si un gate terrain revele avant 6.3 un echec de semantique honnete `cause_label` / `cause_action`, ne pas transformer 6.2 en gros chantier de rattrapage `projection_validity`. Re-aligner d'abord la promesse story-level, garder 6.2 ouverte, puis faire de 6.3 la prochaine story requise.
- Disposition post-retro 2026-04-22 : l'intention structurelle non livree de 6.2 n'est plus executee dans Epic 6. Elle est re-homee vers `pe-epic-7`. Epic 6 se clot sur l'explicabilite par etape et la semantique honnete ; aucune reprise de developpement ne repart de 6.2.

---

### Story 6.3 : Traduction cause canonique → cause_label / cause_action stables — action proposée uniquement si une remédiation utilisateur existe

En tant qu'utilisateur,
je veux que chaque cause d'échec canonique du moteur soit traduite en un libellé stable et lisible, et qu'une action soit proposée uniquement lorsqu'une remédiation accessible par l'utilisateur existe — et lorsqu'il n'y en a pas, que le système le dise explicitement plutôt que de rester silencieux,
afin que le diagnostic soit toujours actionnable quand quelque chose peut être fait, et honnête quand rien ne peut l'être.

**Acceptance Criteria :**

**Given** un équipement bloqué par un échec de mapping (classe 1)
**When** l'utilisateur lit le diagnostic
**Then** `cause_label` est renseigné (non-null, lisible par un humain)
**And** `cause_action` est renseigné uniquement si l'utilisateur peut corriger le mapping (ex. corriger le generic_type dans Jeedom) — sinon il est explicitement null (FR32)

**Given** un équipement bloqué par une invalidité HA (classe 2, ex. `ha_missing_command_topic`)
**When** l'utilisateur lit le diagnostic
**Then** `cause_label` est « Projection HA incomplète — commande requise absente » (ou équivalent)
**And** `cause_action` est null ou indique explicitement qu'aucune action utilisateur directe n'existe (FR33) — la contrainte structurelle dépend de l'appareil lui-même

**Given** un équipement bloqué par une gouvernance de scope (`ha_component_not_in_product_scope`)
**When** l'utilisateur lit le diagnostic
**Then** `cause_label` est renseigné (non-null)
**And** `cause_action` est null ou indique « non ouvert dans ce cycle » — pas « configurer X » (FR33)

**Given** un équipement bloqué par une exclusion de scope contrôlée par l'utilisateur
**When** l'utilisateur lit le diagnostic
**Then** `cause_action` pointe explicitement vers l'action de scope (ex. « Retirer cet équipement des exclusions »)

**Given** 100 % des équipements dans le diagnostic
**When** le champ `cause_label` est inspecté
**Then** il n'est jamais null — chaque équipement a une explication de cause lisible par un humain (FR32)

**Dev notes :**
- FR32 : `cause_label` toujours renseigné ; `cause_action` uniquement si remédiation utilisateur existe
- FR33 : pas de fausse promesse d'action — si rien n'est actionnable par l'utilisateur, l'exprimer explicitement
- Mise à jour de `cause_mapping.py` pour couvrir tous les nouveaux reason_codes des classes 2 et 3
- Note UX : story qui modifie `cause_label` / `cause_action` sur une surface critique → artefact visuel prescriptif + gate terrain avant done
- Regle d'execution : gate terrain "no faux CTA" obligatoire sur les cas step 2 / step 3 / step 4
- FR32, FR33

---

## Epic 7 — L'actionnabilite devient une capacite produit reelle par ouverture gouvernee du perimetre HA

L'utilisateur ne voit une action que lorsqu'elle repose sur une surface produit reellement ouverte, supportee et testee. Le mainteneur ouvre progressivement le perimetre HA selon FR40 / NFR10, expose `projection_validity` de facon additive, puis n'autorise des CTA utilisateur que pour les remediations effectivement disponibles.

### Disposition de cloture 2026-04-30 — correct-course

**Statut** : Epic clos sur la valeur reellement livree par les stories 7.1, 7.2, 7.3 et 7.4.

**Valeur livree** :
- `projection_validity` expose de bout en bout dans le contrat 4D sans regression (Story 7.1)
- `HA_COMPONENT_REGISTRY` modelise 9 composants HA `connus` avec contraintes structurelles (Story 7.2)
- `validate_projection()` couvre cas nominaux et cas d'echec representatifs sur les types de la vague cible (Story 7.3)
- `PRODUCT_SCOPE` etendu de `["light", "cover", "switch"]` a `["light", "cover", "switch", "sensor", "binary_sensor"]` sous gate FR40 / NFR10 (Story 7.4)
- Gates CI verrouilles : aucun ajout futur a `PRODUCT_SCOPE` sans entree registre + cas nominaux + cas d'echec dans le meme increment

**Re-homing de la story 7.5** : la story 7.5 « Exposition d'actions utilisateur uniquement sur les surfaces reelles et supportees » est re-homee vers `pe-epic-9` car son intention CTA n'a de sens qu'apres existence d'une surface produit reellement publiable. Voir change proposal 5.4 du SCP du 2026-04-30.

**Dette structurelle non livree, re-homee explicitement** : `PRODUCT_SCOPE` est gouverne comme ouvert sur `sensor` et `binary_sensor`, mais le pipeline complet ne publie aucun equipement de ces types vers HA. Causes confirmees par audit code (correct-course du 2026-04-30) :
- aucun `SensorMapper` ni `BinarySensorMapper` dans `resources/daemon/mapping/` (3 mappers seulement : light, cover, switch)
- aucune methode `publish_sensor` / `publish_binary_sensor` cote publisher
- dispatch `resources/daemon/transport/http_server.py:1031-1224` = 3 elif hardcodes par type, avec skip silencieux ligne 1047 si aucun mapper ne matche
- la regle §11 du cadrage initial (« degradation elegante : publier en sensor/button par defaut plutot que skip silencieux quand le typage Jeedom permet une projection structurellement valide ») n'a jamais ete cablee

Cette dette est traitee dans deux nouveaux epics ouverts par le SCP du 2026-04-30 :
- `pe-epic-8` — refactor dispatch + registry-driven (zero nouveau comportement, gate golden-file)
- `pe-epic-9` — vague 1 d'extension reelle (mappers + publishers + `FallbackMapper` §11 terminal)

**Regle de fond reaffirmee** : « publier en degradation elegante plutot qu'en skip silencieux ; n'omettre que quand aucune projection structurellement valide n'existe » (cadrage `docs/cadrage_plugin_jeedom_ha_bmad.md` §11). Cette regle n'etait pas une option — c'etait une promesse cadrage non traduite en backlog. Elle devient story-level dans `pe-epic-9`.

**Aucune reprise de developpement ne repart d'Epic 7.** Les stories 7.1-7.4 restent done. La story 7.5 ne s'execute plus dans cet epic.

### Story 7.1 : Enrichissement additif du contrat 4D — `projection_validity` est expose de bout en bout sans regression sur le schema canonique

En tant que mainteneur,
je veux exposer le sous-bloc `projection_validity` de bout en bout dans le contrat 4D sans supprimer, renommer ni deplacer aucun champ existant,
afin de rendre visible la realite structurelle de la projection avant toute promesse d'action utilisateur.

**Acceptance Criteria :**

**Given** la sortie de diagnostic d'une operation de sync
**When** elle est comparee au schema baseline du cycle
**Then** tous les champs historiques restent presents avec les memes noms, types et semantiques
**And** le diff ne montre que des ajouts additifs documentes

**Given** un equipement ayant atteint l'etape 3
**When** le diagnostic est inspecte
**Then** `projection_validity` est present avec `is_valid`, `missing_fields`, `missing_capabilities`, `reason_code`

**Given** un equipement n'ayant pas atteint l'etape 3
**When** le diagnostic est inspecte
**Then** `projection_validity` est tout de meme present avec un statut explicite de skip

**Given** une evolution de cette story
**When** elle est revue
**Then** elle ne modifie pas `cause_action` et n'introduit aucun nouveau CTA utilisateur

**Dev notes :**
- reprend l'intention structurelle non livree de la 6.2 initialement planifiee
- AR11 / FR34 / NFR12
- aucun recalibrage UX ni wording opportuniste dans cette story

---

### Story 7.2 : Vague cible HA — les types candidats sont modelises dans le registre comme `connus`, avec contraintes explicites et perimetre borne

En tant que mainteneur,
je veux definir une premiere vague d'ouverture HA explicitement bornee dans le registre, avec contraintes documentees et cas cibles identifies,
afin de preparer une ouverture produit pilotable plutot qu'une extension opportuniste du scope.

**Acceptance Criteria :**

**Given** la vague cible `pe-epic-7`
**When** elle est documentee dans le registre et les artefacts de story
**Then** chaque type vise dispose d'une entree explicite dans `HA_COMPONENT_REGISTRY` avec `required_fields` et `required_capabilities`

**Given** un type hors vague
**When** l'epic est execute
**Then** il n'entre pas implicitement dans la vague cible et ne devient pas ouvrable par effet de bord

**Given** la definition de la vague
**When** elle est relue
**Then** elle reste bornee a un ensemble restreint de types HA testables dans le meme increment

**Dev notes :**
- AR4 / AR6
- cette story construit l'etat `connu`, pas l'etat `ouvert`
- aucun changement de `PRODUCT_SCOPE` dans cette story

---

### Story 7.3 : Validation de projection de la vague cible — cas nominaux et cas d'echec representatifs rendent les types `validables`

En tant que mainteneur,
je veux prouver que les types de la vague cible sont structurellement validables par `validate_projection()`,
afin de satisfaire la condition 2 de FR40 avant toute ouverture produit.

**Acceptance Criteria :**

**Given** chaque type de la vague cible
**When** `validate_projection()` est executee sur un cas nominal representatif
**Then** `is_valid=True` est obtenu sans dependance a la pile complete

**Given** chaque type de la vague cible
**When** `validate_projection()` est executee sur un cas d'echec representatif
**Then** `is_valid=False` est obtenu avec un `reason_code` explicite et stable

**Given** les etats du registre
**When** un type a des preuves nominales et d'echec
**Then** il est traite comme `validable`, distinct de `ouvert`

**Dev notes :**
- FR42 / AR7 / AR6
- tests executables en isolation
- aucun CTA utilisateur nouveau dans cette story

---

### Story 7.4 : Gouvernance d'ouverture de la vague cible — `PRODUCT_SCOPE` n'evolue que sous FR40 / NFR10 dans le meme increment

En tant que mainteneur,
je veux ouvrir les types de la vague cible dans `PRODUCT_SCOPE` uniquement lorsque les trois preuves FR40 sont reunies dans le meme increment,
afin que l'ouverture produit soit gouvernee, testable et non arbitraire.

**Acceptance Criteria :**

**Given** un type de la vague cible propose pour ouverture
**When** son ajout a `PRODUCT_SCOPE` est revu
**Then** l'increment contient simultanement : l'entree de registre, les preuves nominales et d'echec de validation, et un test de non-regression diagnostic

**Given** une tentative d'ajout a `PRODUCT_SCOPE` sans ces preuves
**When** la suite FR40 / NFR10 est executee
**Then** l'ajout est rejete explicitement

**Given** un type ouvert de la vague
**When** le cycle s'execute
**Then** il est distingue des types seulement `connus` ou `validables`

**Dev notes :**
- FR39 / FR40 / NFR10 / AR13
- story unique autorisee a modifier `PRODUCT_SCOPE`
- toute regression du diagnostic bloque la cloture

---

### Story 7.5 (re-homee 2026-04-30 vers `pe-epic-9` Story 9.5) — artefact historique

**Statut** : `historical-artifact-rehomed`
**Epic d'origine** : `pe-epic-7` — L'actionnabilite devient une capacite produit reelle par ouverture gouvernee
**Disposition BMAD** : story re-homee vers `pe-epic-9` Story 9.5

#### Correct-course 2026-04-30 — Disposition opposable

- Cette story n'est plus un item executable du backlog actif de `pe-epic-7`.
- L'audit du correct-course du 2026-04-30 a montre que sa promesse — exposer des CTA seulement sur des surfaces reelles — ne pouvait pas etre tenue dans `pe-epic-7` car aucune publication reelle de `sensor` / `binary_sensor` n'existait : le `PRODUCT_SCOPE` etait gouverne ouvert mais aucun mapper ni publisher ne livrait d'equipement de ces types.
- La capacite est re-homee vers `pe-epic-9` sous forme de **Story 9.5 — Exposition d'actions utilisateur sur les surfaces reellement ouvertes par la vague 1**, executee apres livraison effective des Stories 9.1 a 9.4 (`SensorMapper` + `BinarySensorMapper` + `ButtonMapper` + `FallbackMapper`).
- Aucun developpement supplementaire ne doit repartir de cette section.
- Le contenu original (acceptance criteria + dev notes) est conserve sous forme historique ci-dessous comme reference de l'intention initiale ; il n'est pas le contrat actif.

##### Contenu original (reference historique uniquement)

> En tant qu'utilisateur,
> je voulais voir une action seulement lorsqu'elle correspond a une remediation reellement disponible dans jeedom2ha ou Jeedom standard,
> afin que le diagnostic reste honnete et utile apres l'ouverture produit.
>
> AC originaux : `cause_action` pointe vers une remediation reelle si elle existe, `null` sinon ; gate terrain `no faux CTA` ; FR32 / FR33 reappliques uniquement aux surfaces reelles ouvertes ; aucun CTA speculatif.
>
> Ces criteres restent valides en intention et sont repris explicitement dans Story 9.5 de `pe-epic-9`, mais pour la vague 1 effectivement ouverte (sensor / binary_sensor / button) plutot qu'une vague abstraite.

---

## Epic 8 — Refactor dispatch et registry-driven publishers (zero nouveau comportement)

Le pipeline actuel hardcode la cascade `LightMapper -> CoverMapper -> SwitchMapper` et trois elif de publication par type dans `resources/daemon/transport/http_server.py:1031-1224`. Cette structure interdit toute extension a sensor/binary_sensor (deja gouvernes dans `PRODUCT_SCOPE` apres Story 7.4) et a tout type futur sans dupliquer ~50 lignes par ajout. Cet epic refactore le dispatch en registry-driven, conserve strictement le comportement 1:1 sur les types existants, et reserve un slot terminal `FallbackMapper` cable mais no-op pour que `pe-epic-9` n'ait qu'a y brancher la regle §11 du cadrage initial sans retoucher la chaine.

**Cadre de garantie** : aucune story de cet epic n'introduit un nouveau type publie, n'ouvre `PRODUCT_SCOPE`, ni ne modifie `cause_action` / `cause_label` / `reason_code`. Le diagnostic, le contrat 4D, les counters et les decisions de publication doivent rester strictement identiques sur les 30 equipements de reference (gate golden-file Story 8.4). Si un test golden-file revele un drift, le refactor revient en arriere ; il n'est pas autorise a "ameliorer" accidentellement un comportement existant.

### Story 8.1 : MapperRegistry — dispatch deterministe et slot terminal reserve

En tant que mainteneur,
je veux un `MapperRegistry` qui enregistre les mappers HA dans un ordre deterministe et reserve explicitement un slot terminal pour un futur `FallbackMapper`,
afin de remplacer la cascade hardcodee `LightMapper -> CoverMapper -> SwitchMapper` par une iteration registry-driven sans introduire de nouveau comportement.

**Acceptance Criteria :**

**Given** le registre des mappers
**When** il est inspecte au demarrage du daemon
**Then** il contient dans cet ordre exact : `LightMapper`, `CoverMapper`, `SwitchMapper`, `FallbackMapper` (terminal)

**Given** le `FallbackMapper` est appele dans cet epic
**When** son resultat est inspecte
**Then** il retourne `None` systematiquement (slot cable, comportement reel ouvert dans `pe-epic-9`)

**Given** une iteration registry-driven sur un equipement eligible
**When** elle est comparee a la cascade hardcodee actuelle sur les 30 equipements de reference
**Then** le mapper qui produit un mapping non-`None` est strictement le meme dans les deux paths

**Dev notes :**
- AR3 / FR15 (faire evoluer les regles de mapping sans modifier l'ordre canonique des etapes)
- aucun changement comportemental cote light, cover, switch
- le slot `FallbackMapper` est cable dans le registre mais retourne `None` ; toute logique reelle appartient a `pe-epic-9`
- pas de modification de `PRODUCT_SCOPE` ni de `HA_COMPONENT_REGISTRY` dans cette story

---

### Story 8.2 : PublisherRegistry — dispatch table `ha_entity_type` -> methode publish

En tant que mainteneur,
je veux un `PublisherRegistry` qui mappe un `ha_entity_type` vers la methode `publish_*` correspondante du `DiscoveryPublisher`,
afin de remplacer les trois elif hardcodes de `_run_sync` par une dispatch table extensible.

**Acceptance Criteria :**

**Given** le registre des publishers
**When** il est inspecte au demarrage du daemon
**Then** il contient au moins les entrees `light -> publish_light`, `cover -> publish_cover`, `switch -> publish_switch`

**Given** un `mapping.ha_entity_type` connu
**When** la methode publish correspondante est resolue via le registre
**Then** elle est strictement la meme que celle invoquee par la branche elif actuelle pour ce type

**Given** un `mapping.ha_entity_type` inconnu du registre
**When** la resolution est tentee
**Then** elle echoue de facon explicite et non silencieuse, et la non-publication est tracee comme un defaut de couverture publisher (pas comme un skip silencieux)

**Dev notes :**
- AR3 / FR27 (resultat publication separe de la decision)
- aucun nouveau publisher cree dans cette story
- l'echec sur type inconnu doit produire un log d'erreur clair et un `publication_result` non-`success`, pas un `continue` discret
- les types `sensor` / `binary_sensor` (deja dans `PRODUCT_SCOPE`) ne sont pas ajoutes dans cette story ; ils seront ajoutes par `pe-epic-9` au moment ou les publishers correspondants existeront

---

### Story 8.3 : Refactor `http_server._run_sync` — boucle dispatch unique et compteurs generiques

En tant que mainteneur,
je veux une boucle de dispatch unique dans `_run_sync` qui delegue mapping et publication aux deux registries,
afin que l'ajout d'un nouveau type HA ne necessite plus de modifier `http_server.py`.

**Acceptance Criteria :**

**Given** la fonction `_run_sync` apres refactor
**When** son code est inspecte
**Then** la cascade `LightMapper -> CoverMapper -> SwitchMapper` (lignes 1040-1047 actuelles) est remplacee par une iteration `mapper_registry`
**And** les trois branches `elif mapping.ha_entity_type == "light" / "cover" / "switch"` (lignes 1072 / 1124 / 1175 actuelles) sont remplacees par une seule branche generique qui resout publish via `publisher_registry`

**Given** la structure `mapping_counters`
**When** elle est inspectee apres refactor
**Then** elle est generee dynamiquement par `ha_entity_type` (un quadruplet `<type>_sure / probable / ambiguous / published / skipped` par type connu du registre) au lieu d'etre hardcodee sur `lights_*` / `covers_*` / `switches_*`

**Given** les 30 equipements de reference (snapshot pre-refactor)
**When** une sync est executee post-refactor
**Then** chaque equipement a strictement le meme `mapping`, `decision`, `publication_result`, `cause_label`, `cause_action`, `reason_code`, et la meme entree dans `mapping_counters`

**Dev notes :**
- aucune modification de `decide_publication` (etape 4)
- aucune modification de `validate_projection` (etape 3)
- aucune modification de `cause_mapping`
- les counters sont alimentes par le meme enum d'`ha_entity_type` que le registry, pas par des cles hardcodees
- la cascade est remplacee, pas etendue : si un nouveau mapper est ajoute, il l'est par le registre, pas par modification de cette boucle

---

### Story 8.4 : Gate golden-file de non-regression sur 30 equipements de reference

En tant que mainteneur,
je veux un test golden-file qui compare snapshot publication + diagnostic avant et apres refactor sur un corpus reproductible de 30 equipements,
afin que `pe-epic-8` ne puisse cloturer que si la parite comportementale est strictement preservee.

**Acceptance Criteria :**

**Given** un corpus reproductible de 30 equipements de reference (light, cover, switch + cas ambigus + cas non-eligibles + cas eligibles bloques par scope ou par validation HA)
**When** une sync complete est executee sur ce corpus avant et apres le refactor
**Then** la sortie diagnostic complete (mapping, decision, publication_result, contrat 4D, counters) est strictement identique entre les deux runs

**Given** un drift est detecte par le golden-file
**When** la story 8.4 est revue
**Then** la cloture de l'epic est bloquee tant que la parite n'est pas restauree
**And** aucune justification de type "amelioration accidentelle" n'est acceptable dans cet epic

**Given** le test golden-file
**When** il est ajoute a la suite CI
**Then** il s'execute sur chaque PR future qui touche `mapping/`, `transport/`, `discovery/` ou `validation/`
**And** il devient la baseline de regression-control utilisee par toutes les stories de `pe-epic-9`

**Dev notes :**
- gate de cloture epic-level
- corpus de 30 equipements stocke comme fixture deterministe sous `resources/daemon/tests/fixtures/golden_corpus/` (pas de mock random)
- la fixture inclut au minimum : 10 lights, 8 covers, 5 switches, 3 ambigus, 2 non-eligibles, 2 valides bloques par scope

---

### Gates epic-level pe-epic-8

- aucune story ne modifie `PRODUCT_SCOPE` ;
- aucune story n'introduit un nouveau type publie cote HA ;
- aucune story ne modifie `cause_label`, `cause_action`, `reason_code` ou la hierarchie des causes ;
- toute story qui touche au dispatch est gardee par le golden-file 8.4 ;
- la cloture epic exige que les 30 equipements de reference produisent une sortie strictement identique avant et apres refactor.

---

## Epic 9 — Vague 1 d'extension reelle : sensor / binary_sensor / button + degradation elegante terminale

`PRODUCT_SCOPE` etait gouverne ouvert sur `sensor` et `binary_sensor` depuis Story 7.4, mais aucun equipement de ces types n'arrivait reellement dans Home Assistant car ni mappers ni publishers correspondants n'existaient. Cet epic livre la **premiere vague de publication reelle** alimentee par `_bmad-output/planning-artifacts/ha-projection-reference.md` (extraction officielle de `docs/jeedom_homebridge_homeassistant_optionB_reference.xlsx`, 2026-04-30) et cable enfin la regle §11 du cadrage initial : « degradation elegante en sensor/button par defaut plutot que skip silencieux quand le typage Jeedom permet une projection structurellement valide ». La vague est volontairement bornee : seuls `sensor`, `binary_sensor` et `button` sont introduits ici ; `number`, `select`, `climate` et le reste des 31 composants HA documentes par l'Excel restent hors-vague.

**Pre-requis** : `pe-epic-8` clos (`MapperRegistry` + `PublisherRegistry` + slot `FallbackMapper` no-op + golden-file 8.4 verts sur 30 equipements de reference).

**Source de verite** : `_bmad-output/planning-artifacts/ha-projection-reference.md`. Les `required_fields` de `sensor.mqtt`, `binary_sensor.mqtt` et `button.mqtt` extraits du fichier `HA_MQTT_Required_Fields` (77 contraintes au total) servent de contrat operationnel pour les nouveaux mappers et la validation projection deja gouvernee en Story 7.3.

**Cadre** : aucune story de cet epic n'ouvre `PRODUCT_SCOPE` au-dela de `["light", "cover", "switch", "sensor", "binary_sensor", "button"]`. L'ajout de `button` dans `PRODUCT_SCOPE` se fait dans Story 9.3 sous gate FR40 / NFR10 conformement a la regle de gouvernance posee par Story 7.4. Les counters golden-file de Story 8.4 sont etendus aux nouveaux types ; la non-regression sur le corpus initial reste exigee.

### Story 9.1 : SensorMapper + publish_sensor — Info numeric et capteurs simples

En tant que mainteneur,
je veux un `SensorMapper` qui projette les commandes Jeedom de type `Info` numeric (temperature, humidite, puissance, luminosite, etc.) en entite HA `sensor`,
afin que les capteurs simples deja typés correctement dans Jeedom apparaissent automatiquement dans Home Assistant.

**Acceptance Criteria :**

**Given** un eqLogic Jeedom avec au moins une commande Info numeric typee (TEMPERATURE, HUMIDITY, POWER, ENERGY, etc.)
**When** le `SensorMapper` est invoque dans la cascade registry-driven
**Then** un `MappingResult` non-`None` est produit avec `ha_entity_type = "sensor"`, `state_topic` derive de la commande source, `device_class` resolu par le type generique, et `unit_of_measurement` resolu par le sous-type

**Given** le mapping issu de `SensorMapper`
**When** il passe par `validate_projection()` (Story 3.2 + Story 7.3)
**Then** `is_valid = True` sur les cas nominaux derives de `ha-projection-reference.md` (required_fields = `availability > keys > topic`, `platform`, `state_topic`)

**Given** la methode `publish_sensor` du `DiscoveryPublisher`
**When** elle est appelee sur un mapping sensor valide
**Then** elle produit un payload MQTT Discovery conforme a la documentation officielle HA (`sensor.mqtt`)
**And** elle est enregistree dans `PublisherRegistry` sous la cle `sensor`

**Given** le golden-file 8.4
**When** il est etendu avec 5 equipements sensor representatifs
**Then** la non-regression du corpus initial (30 equipements) reste verte

**Dev notes :**
- AR3 / AR4 / FR11 / FR16 / FR26
- mapping des types generiques Jeedom Info numeric -> HA `device_class` est table-driven, derive de `Jeedom_Generic_Types` de l'Excel reference
- aucun `cause_action` introduit dans cette story (la story 9.5 re-homee depuis 7.5 traite les CTA)

---

### Story 9.2 : BinarySensorMapper + publish_binary_sensor — Info binary (presence, ouverture, fuite, ...)

En tant que mainteneur,
je veux un `BinarySensorMapper` qui projette les commandes Jeedom de type `Info` binary (presence, ouverture, fuite, mouvement, etc.) en entite HA `binary_sensor`,
afin que les capteurs binaires correctement typés en Jeedom apparaissent automatiquement dans Home Assistant.

**Acceptance Criteria :**

**Given** un eqLogic Jeedom avec au moins une commande Info dont le sous-type est `binary` (PRESENCE, OPENING, SMOKE, FLOOD, MOTION, etc.)
**When** le `BinarySensorMapper` est invoque dans la cascade
**Then** un `MappingResult` non-`None` est produit avec `ha_entity_type = "binary_sensor"`, `state_topic` derive, `device_class` resolu par le type generique

**Given** le mapping issu de `BinarySensorMapper`
**When** il passe par `validate_projection()`
**Then** `is_valid = True` sur cas nominaux conformes a `ha-projection-reference.md` (required_fields = `availability > keys > topic`, `platform`, `state_topic`)

**Given** la methode `publish_binary_sensor` du `DiscoveryPublisher`
**When** elle est appelee sur un mapping valide
**Then** elle produit un payload MQTT Discovery conforme a `binary_sensor.mqtt`
**And** elle est enregistree dans `PublisherRegistry` sous la cle `binary_sensor`

**Given** un equipement portant a la fois des Info numeric et des Info binary
**When** la cascade registry-driven est executee
**Then** l'ordre `BinarySensorMapper` < `SensorMapper` est determine de facon deterministe par le contenu du registre (decision documentee story-level en consensation avec l'architecte avant implementation)

**Dev notes :**
- AR3 / AR4 / FR11 / FR16 / FR26
- 5 equipements binary_sensor representatifs ajoutes au golden-file 8.4
- la coexistence Info numeric + Info binary sur un meme equipement releve d'une regle de priorite story-level a documenter dans la story file (pas hardcodee)

---

### Story 9.3 : ButtonMapper + publish_button + ouverture `button` dans PRODUCT_SCOPE sous FR40 / NFR10

En tant que mainteneur,
je veux un `ButtonMapper` qui projette les commandes Jeedom Action ponctuelles (sans etat persistent, ex. scenarios run, commandes one-shot) en entite HA `button`,
afin que les actions discretes Jeedom soient declenchables depuis Home Assistant.

**Acceptance Criteria :**

**Given** un eqLogic Jeedom avec au moins une commande Action ponctuelle non couverte par light/cover/switch (ex. scenario, action one-shot)
**When** le `ButtonMapper` est invoque dans la cascade
**Then** un `MappingResult` non-`None` est produit avec `ha_entity_type = "button"`, `command_topic` derive

**Given** la methode `publish_button` du `DiscoveryPublisher`
**When** elle est appelee sur un mapping valide
**Then** elle produit un payload MQTT Discovery conforme a `button.mqtt`
**And** elle est enregistree dans `PublisherRegistry` sous la cle `button`

**Given** la modification `PRODUCT_SCOPE += ["button"]`
**When** elle est revue par les gates FR40 / NFR10
**Then** elle inclut dans le meme increment : entree `button` deja presente dans `HA_COMPONENT_REGISTRY` (Story 7.2), preuves nominales et d'echec `validate_projection()` pour `button`, test de non-regression diagnostic, golden-file 8.4 etendu

**Given** une tentative d'ajout a `PRODUCT_SCOPE` sans ces preuves dans le meme increment
**When** la suite FR40 / NFR10 est executee
**Then** l'ajout est rejete (regle de gouvernance posee par Story 7.4)

**Dev notes :**
- AR13 / FR39 / FR40 / NFR10
- story unique de pe-epic-9 autorisee a modifier `PRODUCT_SCOPE`
- 3 equipements button representatifs ajoutes au golden-file 8.4 (incluant scenario Jeedom)
- la decision d'inclure `button` dans la vague 1 (vs la repousser) est arbitree par le besoin de couverture des scenarios cite dans cadrage §5

---

### Story 9.4 : FallbackMapper §11 — degradation elegante terminale (publier sensor/button par defaut plutot que skip silencieux)

En tant qu'utilisateur,
je veux que les equipements Jeedom dont le typage permet une projection structurellement valide (au moins une commande Info ou une commande Action) soient publies par defaut en `sensor` ou `button` plutot qu'omis silencieusement,
afin de tenir la promesse §11 du cadrage initial : « degradation elegante : sensor/button plutot qu'un type 'riche' incorrect ».

**Acceptance Criteria :**

**Given** un eqLogic Jeedom eligible
**When** aucun mapper specifique (Light, Cover, Switch, BinarySensor, Sensor, Button) n'a produit de `MappingResult` non-`None`
**Then** le `FallbackMapper` (slot terminal cable en Story 8.1) est invoque

**Given** un eqLogic Jeedom avec au moins une commande `Info` non typee specifiquement
**When** le `FallbackMapper` est invoque
**Then** il produit un `MappingResult` `ha_entity_type = "sensor"` avec `confidence = "ambiguous"`, `state_topic` derive de la commande Info la plus exploitable, `cause_code = "fallback_sensor_default"`

**Given** un eqLogic Jeedom avec au moins une commande `Action` non typee specifiquement et sans Info exploitable
**When** le `FallbackMapper` est invoque
**Then** il produit un `MappingResult` `ha_entity_type = "button"` avec `confidence = "ambiguous"`, `command_topic` derive de la commande Action la plus exploitable, `cause_code = "fallback_button_default"`

**Given** un eqLogic Jeedom sans aucune commande Info ni Action exploitable
**When** le `FallbackMapper` est invoque
**Then** il retourne `None`
**And** le diagnostic expose `cause_code = "no_projection_possible"` (pas un skip silencieux)

**Given** tout `MappingResult` produit par le `FallbackMapper` (sensor, button, ou retour `None`)
**When** son `cause_action` est inspecte
**Then** `cause_action = None` strictement, sans exception
**And** aucun CTA utilisateur n'est expose pour les equipements degrades en fallback (regle Epic 6 « no faux CTA » verrouillee Story 6.3)

**Given** un mapping issu du `FallbackMapper`
**When** il passe par `validate_projection()`
**Then** `is_valid` reflete fidelement la realite structurelle (un fallback peut etre invalide HA et c'est traitable explicitement, pas masque)

**Given** le diagnostic d'un equipement projete par `FallbackMapper`
**When** il est inspecte
**Then** `cause_label` indique clairement « projection en degradation elegante » et la confiance reste `ambiguous` pour signaler a l'utilisateur que le typage Jeedom pourrait etre ameliore

**Dev notes :**
- regle §11 du cadrage initial (`docs/cadrage_plugin_jeedom_ha_bmad.md`) enfin cablee story-level
- aucun retour au skip silencieux ligne 1047 du `_run_sync` historique
- 5 equipements de fallback ajoutes au golden-file 8.4 (cas Info sans typage, cas Action sans typage, cas rien d'exploitable)
- le `FallbackMapper` n'ouvre pas de nouveau type cote `PRODUCT_SCOPE` : il s'appuie uniquement sur `sensor` et `button` deja ouverts (Stories 7.4 et 9.3)
- la confiance `ambiguous` permet de filtrer ces cas en diagnostic et d'indiquer une remediation utilisateur via la story 9.5 (« completer le typage Jeedom ») seulement quand cette remediation est reellement actionnable — par defaut, `cause_action = None`
- conformite stricte avec la regle Epic 6 « no faux CTA » (Story 6.3) : aucun cause_action expose tant qu'aucune surface reelle ne le justifie ; cette story ne change pas cette posture, elle l'applique a la nouvelle classe d'equipements degrades
- les trois nouveaux cause_codes (`fallback_sensor_default`, `fallback_button_default`, `no_projection_possible`) sont ajoutes a `cause_mapping.py` selon la convention de centralisation introduite par Epic 4 du cycle V1.1 Pilotable et reaffirmee Story 6.3 (cause_code -> cause_label / cause_action canoniques) ; aucun string literal cause_code disperse dans le code des mappers ou du publisher
- ces trois cause_codes restent stables dans le contrat backend (`reason_code` / `cause_code`) et leur traduction UI (`cause_label`) suit la regle FR32 etablie par Epic 6 (cause_label toujours non-null)

---

### Story 9.5 (re-homee depuis Story 7.5 le 2026-04-30) : Exposition d'actions utilisateur sur les surfaces reellement ouvertes par la vague 1

En tant qu'utilisateur,
je veux voir une action seulement lorsqu'elle correspond a une remediation reellement disponible apres l'ouverture de la vague 1 (`sensor`, `binary_sensor`, `button`),
afin que le diagnostic reste honnete et utile une fois que la vague 1 est en production.

**Pre-requis story-level** : Stories 9.1, 9.2, 9.3 et 9.4 closes ; le golden-file 8.4 reste vert ; la vague 1 est effectivement publiee sur la box reelle d'Alexandre (gate terrain comptage epic-level 9 atteint).

**Acceptance Criteria :**

**Given** un equipement publie en `sensor` / `binary_sensor` / `button` par un mapper specifique (Stories 9.1, 9.2, 9.3) avec une remediation reellement disponible (ex. corriger un `device_class` errone, completer un sous-type Jeedom)
**When** le diagnostic est affiche
**Then** `cause_action` pointe vers cette remediation reelle, executable et supportee
**And** `cause_label` decrit la cause en langage produit conforme FR32

**Given** un equipement publie en `sensor` ou `button` par le `FallbackMapper` (Story 9.4) avec une remediation reellement disponible (« completer le typage generique Jeedom »)
**When** le diagnostic est affiche
**Then** `cause_action` pointe vers la remediation explicite « completer le typage Jeedom » (single specific action)
**And** la confiance reste `ambiguous`

**Given** un equipement de la vague 1 pour lequel aucune remediation utilisateur directe n'existe (ex. limitation HA externe, contrainte structurelle non remediable)
**When** le diagnostic est affiche
**Then** `cause_action` reste `null`
**And** `cause_label` est non-null et explicite (FR32) — la couche d'affichage conserve le message standardise sans faux CTA

**Given** un equipement hors vague 1 (type non encore ouvert dans `PRODUCT_SCOPE`)
**When** le diagnostic est affiche
**Then** la story 9.5 ne modifie ni `cause_label` ni `cause_action` pour cet equipement
**And** la regle « no faux CTA » de Story 6.3 reste verrouillee

**Given** un changement story-level touchant `cause_action` pour la vague 1
**When** la story est validee
**Then** elle passe un gate terrain `no faux CTA` sur des cas reels representatifs de la vague 1 (au minimum 5 sensor, 5 binary_sensor, 3 button, 5 fallback) sur la box reelle d'Alexandre

**Dev notes :**
- FR32 / FR33 appliques uniquement aux surfaces reelles ouvertes par la vague 1 (Stories 9.1, 9.2, 9.3, 9.4)
- aucune extension a `number`, `select`, `climate` ou aux types hors vague 1
- aucun retour a un CTA speculatif du type « choisir manuellement le type »
- conservation stricte de la posture Epic 6 « no faux CTA » : tout doute sur la reelle disponibilite d'une remediation entraine `cause_action = null`
- les nouveaux cause_action introduits dans cette story (typiquement « completer le typage Jeedom ») sont centralises dans `cause_mapping.py` selon la convention Epic 4 V1.1 et Story 6.3
- cloture epic-level pe-epic-9 conditionnee a la cloture de cette story apres gate terrain PASS

---

### Gates epic-level pe-epic-9

- chaque ouverture de type dans `PRODUCT_SCOPE` (Story 9.3 pour `button`) respecte FR40 / NFR10 dans le meme increment ;
- le golden-file 8.4 reste vert sur le corpus initial de 30 equipements + s'etend aux nouveaux equipements de la vague 1 ;
- gate terrain de cloture epic = comptage des **nouveaux equipements publies** sur la box reelle d'Alexandre, decompose par type (`sensor`, `binary_sensor`, `button`) et par mapper d'origine (specifique vs `FallbackMapper`), avec ratio « publie / eligible » document story-par-story ;
- aucune story n'introduit `number`, `select`, `climate` ou tout autre type hors vague 1 ;
- la regle §11 du cadrage est verrouillee dans Story 9.4 et ne peut plus etre re-introduite sous forme de skip silencieux ;
- la story 9.5 (re-homee depuis 7.5, voir change proposal 5.4 du SCP du 2026-04-30) cloture l'epic sur l'exposition de CTA limites aux surfaces reellement ouvertes par cette vague.

---

### Note sur les vagues suivantes (hors scope pe-epic-9)

`ha-projection-reference.md` documente 31 composants HA officiels au total ; la vague 1 en couvre 3 nouveaux (`sensor`, `binary_sensor`, `button`), les 3 historiques restant (`light`, `cover`, `switch`). Les 25 composants restants — dont `number`, `select`, `climate` cites dans le PRD V1.1 axe 6 — relevent de **vagues ulterieures** (`pe-epic-10+`) qui s'appuieront sur la meme infrastructure dispatch + registry + golden-file mise en place par `pe-epic-8` et alimentees par le meme `ha-projection-reference.md`. L'ouverture sequentielle reste gouvernee story-par-story sous FR40 / NFR10.

---

## Epic 10 — Vague Homebridge -> HA minimale utile : inventaire cible, scenarios HomeKit, climate, alarme et composites metier gouvernes

`pe-epic-9` a cloture la premiere vague d'extension reelle (`sensor`, `binary_sensor`, `button`) mais n'a pas encore comble le delta entre le perimetre deja prouve via Homebridge/HomeKit et ce qui est effectivement recouvert dans `jeedom2ha`. Cet epic ouvre une **vague de parite minimale utile** : on part de l'audit Homebridge deja archive (`homebridge-homekit-vs-ha-delta-2026-06-07.md`), on exclut explicitement les plateformes annexes, puis on derive les ouvertures HA strictement necessaires a partir de `ha-projection-reference.md`.

**Pre-requis** : `pe-epic-9` clos ; `homebridge-homekit-vs-ha-delta-2026-06-07.md` archive ; `sprint-change-proposal-2026-06-07.md` approuve comme correct-course de cadrage.

**Source de verite** : `_bmad-output/planning-artifacts/ha-projection-reference.md` pour les contraintes HA ; `_bmad-output/planning-artifacts/homebridge-homekit-vs-ha-delta-2026-06-07.md` pour la priorisation Homebridge -> HA ; `_bmad-output/planning-artifacts/sprint-change-proposal-2026-06-07.md` pour le sequencing cible.

**Cadre** : `pe-epic-10` ne convertit pas Homebridge en source de verite technique. Homebridge sert uniquement a dire **quoi couvrir en premier**. Les payloads, validations et ouvertures reelles restent gouvernes par le registre HA, `validate_projection()`, `PRODUCT_SCOPE`, FR40 et NFR10. Les plateformes annexes (`camera`, `SamsungTizen`, `homebridge-alexa`, `homebridge-gsh`) restent hors-scope. Les zones sensibles (`presence`) ou metier non 1:1 (`IQ EV`, `SPA`) ne sont ouvertes qu'apres cadrage explicite.

### Story 10.0 : Prefixe de gel du perimetre Homebridge -> HA vise

En tant que mainteneur,
je veux figer dans un artefact de travail executable la matrice `usage Homebridge -> generic types Jeedom -> composant HA cible -> statut actuel du moteur`,
afin que `pe-epic-10` parte d'un delta reel et partage plutot que d'une hypothese de type HA a ouvrir.

**Acceptance Criteria :**

**Given** l'audit archive dans `homebridge-homekit-vs-ha-delta-2026-06-07.md`
**When** la story de prefixe est executee
**Then** elle produit une matrice lisible couvrant au minimum :
**And** les familles deja bien couvertes (`light`, `cover`, `switch`, `sensor`, `binary_sensor`)
**And** les familles encore hors scope ou non equivalentes (`scenarios HomeKit`, `climate`, `alarm_control_panel`, composites `IQ EV` / `SPA`)

**Given** une famille Homebridge candidate
**When** elle est inscrite dans la matrice
**Then** la ligne documente explicitement :
**And** un exemple representatif ;
**And** le generic type Jeedom ou la famille source quand elle est connue ;
**And** le composant HA cible probable ;
**And** le statut courant du moteur (`deja couvert`, `ouvert mais a verifier`, `hors scope`, `ambigu`)

**Given** une plateforme annexe ou un usage explicitement exclu (`camera`, `samsung`, `alexa`, `gsh`, monitoring faible valeur)
**When** la matrice est finalisee
**Then** ces cas sont classes hors `pe-epic-10`
**And** ils ne peuvent pas etre utilises pour justifier une ouverture de type dans cet epic

**Dev notes :**
- story documentaire de prefixe obligatoire avant toute ouverture technique
- source terrain = audit transmis par `ClawBox`, pas de nouveau scan
- sert de base de preuve pour toutes les stories suivantes de `pe-epic-10`

---

### Story 10.1 : Verification et completion du chemin `button` pour les 5 scenarios HomeKit visibles

En tant qu'utilisateur,
je veux retrouver dans Home Assistant les scenarios Jeedom qui etaient visibles cote Maison/Siri via Homebridge,
afin que les raccourcis du quotidien reapparaissent dans HA sans attendre l'ouverture de tous les composants riches.

**Acceptance Criteria :**

**Given** les 5 scenarios identifies par l'audit (`Tout eteindre`, `ambiance cinema`, `ambiance coucher`, `Ambiance lumineuse`, `Lumieres terrasse`)
**When** la matrice prefixe 10.0 est comparee au comportement reel du moteur
**Then** chaque scenario est classe dans l'un des etats suivants :
**And** `deja correctement couvert via button` ;
**And** `partiellement couvert` ;
**And** `non couvert`

**Given** un scenario classe `partiellement couvert` ou `non couvert`
**When** la story est implementee
**Then** le chemin `ButtonMapper` / `publish_button` / diagnostic / golden-file est complete strictement pour fermer cet ecart
**And** aucune reinterpretation en `switch` n'est introduite si `button` est le meilleur atterrissage produit

**Given** la completion de cette story
**When** le gate terrain est execute sur la box reelle
**Then** les 5 scenarios cibles sont soit visibles et declenchables dans HA, soit explicitement traces comme exclus avec raison stable

**Dev notes :**
- cette story peut etre purement de verification si le repo couvre deja tout le besoin ; dans ce cas elle doit le prouver et clore l'ecart proprement
- aucun nouveau type HA n'est ouvert dans cette story
- toute action exposee reste conforme a la regle `no faux CTA`

---

### Story 10.2 : Ouverture gouvernee de `climate` pour les thermostats Homebridge representatifs

En tant qu'utilisateur,
je veux retrouver dans Home Assistant les thermostats deja exposes via Homebridge,
afin que la compatibilite minimale utile couvre aussi le chauffage et les consignes principales.

**Acceptance Criteria :**

**Given** les thermostats representatifs identifies par l'audit (`Thermostat chambre Arthur`, `Thermostat chambre Margaux`, `Thermostat chambre parent`, `Thermostat Galerie`, `Thermostat RDC`, `Thermostat SDB`, `Thermostat SPA`)
**When** la story est cadrée contre `ha-projection-reference.md`
**Then** les contraintes `climate` necessaires sont citees explicitement depuis la reference HA

**Given** un eqLogic Jeedom thermostat correctement type
**When** le mapper `climate` est invoque
**Then** il produit un `MappingResult` `ha_entity_type = "climate"` structurellement valide sur les cas nominaux representatifs
**And** la publication MQTT correspondante est disponible dans `PublisherRegistry`

**Given** l'ouverture de `climate` dans `PRODUCT_SCOPE`
**When** la story est revue
**Then** elle embarque dans le meme increment les preuves FR40 / NFR10 :
**And** cas nominaux ;
**And** cas d'echec de validation ;
**And** golden-file etendu ;
**And** non-regression diagnostic

**Dev notes :**
- premiere vraie ouverture de type nouveau de `pe-epic-10`
- la story doit rester bornee a la compatibilite minimale utile, pas a l'equivalence HVAC exhaustive
- `Thermostat SPA` peut etre garde comme cas representatif mais ne doit pas imposer a lui seul la generalisation de composites metier

---

### Story 10.3 : Evaluation puis ouverture ciblee de `alarm_control_panel` pour `Alarme maison`

En tant qu'utilisateur,
je veux retrouver dans Home Assistant l'alarme deja visible via Homebridge lorsque la projection est structurellement et produitement honnete,
afin que la parite minimale couvre aussi ce point d'usage central sans ouvrir un faux miroir.

**Acceptance Criteria :**

**Given** le cas representatif `Alarme maison` dans la matrice 10.0
**When** la story est executee
**Then** elle tranche explicitement entre :
**And** `ouvrable en alarm_control_panel` ;
**And** `non ouvrable dans cette vague` ;
**And** `necessite un recadrage produit`

**Given** le verdict `ouvrable en alarm_control_panel`
**When** l'implementation est realisee
**Then** elle suit integralement la checklist canonique d'ouverture de type :
**And** contraintes de registre ;
**And** mapper ;
**And** publisher ;
**And** validation ;
**And** PRODUCT_SCOPE ;
**And** golden-file ;
**And** gate terrain

**Given** le verdict `non ouvrable` ou `recadrage produit`
**When** la story est close
**Then** le diagnostic et l'artefact story-level documentent clairement pourquoi l'epic ne prend pas cet axe dans cette vague

**Dev notes :**
- story volontairement decoupee de `climate` car le risque produit et UX n'est pas du meme ordre
- aucune ouverture cosmétique autorisee

---

### Story 10.4 : Cadrage des composites metier `IQ EV` / `SPA` sans ouverture cosmetique

En tant que mainteneur,
je veux expliciter si `IQ EV` et `SPA` relevent d'un simple assemblage de types HA deja ouverts ou d'une vraie equivalence UX/metier supplementaire,
afin de ne pas confondre parite technique minimale et promesse produit excessive.

**Acceptance Criteria :**

**Given** les cas `IQ EV` et `SPA` remontes par l'audit Homebridge
**When** la story est executee
**Then** chacun est classe dans l'une des categories suivantes :
**And** `deja suffisamment couvert par composition de types existants` ;
**And** `necessite une extension bornee de type/de surface` ;
**And** `hors vague pe-epic-10`

**Given** un composite classe `deja suffisamment couvert`
**When** la story est close
**Then** la justification cite les entites HA deja suffisantes (`switch`, `sensor`, `binary_sensor`, eventuellement `climate`)
**And** aucune nouvelle promesse UX n'est ajoutee

**Given** un composite classe `necessite une extension`
**When** la story est close
**Then** elle ne force pas cette extension dans `pe-epic-10`
**And** elle produit un handoff clair vers `pe-epic-11+` ou un futur correct-course

**Dev notes :**
- story de cadrage, pas d'ouverture automatique
- `number` et `select` ne doivent etre introduits ici que si un besoin reel de consigne ou de mode distinct est prouve
- les zones sensibles (`presence`, energie, routage) restent sous gouvernance produit explicite

---

### Story 10.7 : PresenceSwitchMapper — publier `switch` pour les equipements presence actionnables

En tant qu'utilisateur,
je veux retrouver dans Home Assistant les equipements de presence sous forme de switch (etat ON/OFF visible + actionnable),
afin d'obtenir la meme experience que dans HomeKit plutot qu'un binary_sensor (etat seul) + button (action seule) dissocies.

**Acceptance Criteria :**

**Given** un equipement Jeedom avec une info de type PRESENCE et des actions set-on / set-off
**When** le moteur execute l'etape de mapping
**Then** le `PresenceSwitchMapper` produit un `MappingResult` avec `ha_entity_type = "switch"`
**And** le `state_topic` et le `command_topic` sont correctement configures
**And** `switch` etant deja dans `PRODUCT_SCOPE`, aucune ouverture de type supplementaire n'est requise

**Given** un equipement Jeedom avec une info PRESENCE mais sans actions set-on / set-off
**When** le moteur execute l'etape de mapping
**Then** le fallback sur `binary_sensor` est applique (lecture seule)
**And** aucune regression sur les equipements PRESENCE deja publies en binary_sensor

**Given** l'ouverture effective de Story 10.7
**When** la story est revue
**Then** elle embarque dans le meme increment les preuves FR40 / NFR10 :
**And** cas nominaux pour PRESENCE + set-on/set-off → switch
**And** cas nominaux pour PRESENCE seule → binary_sensor (fallback)
**And** cas d'echec de validation
**And** golden-file etendu
**And** non-regression diagnostic

**Given** le deploiement sur box reelle
**When** le gate terrain est execute
**Then** les equipements de presence actionnables (ex : iPhone Alex) apparaissent en `switch` dans HA
**And** l'etat et la commande sont fonctionnels

**Dev notes :**
- `switch` est deja dans `PRODUCT_SCOPE` — pas de nouvelle ouverture de type HA sous FR40
- `PresenceSwitchMapper` doit etre prioritaire sur `BinarySensorMapper` pour les equipements PRESENCE + actions ; non prioritaire sur `SwitchMapper` generique
- conserver la retrocompatibilite : les equipements PRESENCE publies avant cette story (en binary_sensor) doivent soit migrer proprement soit etre documentés comme cas de frontiere
- cadrage explicite approuve par correct-course 2026-06-10 (`sprint-change-proposal-2026-06-10.md`)

---


### Gates epic-level pe-epic-10

- la story 10.0 est obligatoire et close avant toute ouverture de type nouvelle dans l'epic ;
- `ha-projection-reference.md` reste citee ligne de preuve par ligne de preuve pour toute contrainte HA nouvelle ;
- toute ouverture de type dans `PRODUCT_SCOPE` respecte FR40 / NFR10 dans le meme increment ;
- le golden-file de reference herite de `pe-epic-8` reste vert sur le corpus initial et s'etend aux nouveaux cas representatifs de la vague ;
- gate terrain de cloture epic = preuve de parite minimale utile sur les familles retenues par la matrice 10.0, avec statut explicite pour chaque famille (`couvert`, `couvert via type existant`, `ouvert dans l'epic`, `hors scope`, `reporte`) ;
- aucune plateforme annexe ou surface Apple derivee d'une plateforme annexe n'est comptabilisee comme gap `jeedom2ha` dans cet epic.

---

## Epic 11 — Énergie / Routage solaire : restitution discovery lecture seule des équipements de pilotage solaire

L'utilisateur dispose dans HA des équipements énergie/routage solaire de Jeedom, projetés en lecture seule via le pipeline existant. Priorité : P1 MSunPV/RouteurSolaire (eq553, le « cerveau » du routage), P2 chauffe-eau (eq554). Aucun type HA nouveau : `sensor`/`binary_sensor`/`button`/`switch` sont déjà ouverts. Source d'inventaire : `backlog-icebox.md §3`.

### Story 11.1 — MSunPV / RouteurSolaire : sensors lecture seule
(livrée — multi-sensor eq553, 65 capteurs, gate terrain PASS box 192.168.1.21 ; Fix A éligibilité sans generic_type ; voir record `11-1-msunpv-routeursolaire-sensors-lecture-seule.md`)

### Story 11.1.bis — Multi-sensor lifecycle : dépublication exhaustive des sensors secondaires
(livrée — anti-ghosts HA, nettoyage des topics secondaires à la dépublication ; voir SCP 2026-06-17)

### Story 11.2 — Chauffe-eau eq554 : détail routage
Livrée via PR #127 (`5e3d39b`). Projection multi-domaine de l'equipement eq554 : un `switch`, douze `sensor` et un `binary_sensor` sous un device commun, avec depublication domain-aware et persistance cross-reboot. Revue PASS (11/11 AC), 916 tests verts et gate terrain PASS le 2026-06-19 : quatorze entites publiees et `switch.jeedom2ha_554` non `unknown`.

### Story 11.3 — IQ EV Charger (eq583) + Pilotage priorisation solaire (eq628)
Livrée via PR #128 (`3546f22`). Le support generique `SWITCH_*`, le multi-switch structurel et le streaming `SWITCH_STATE` couvrent eq583 et eq628 sans allowlist d'identifiants. Gate terrain PASS le 2026-06-21 : eq583 publie trois `sensor`, deux `binary_sensor` et trois `switch`; eq628 publie quatre `switch`; tous les etats actionnables observes sont non `unknown`. Le controle de onze autres commandes `SWITCH_*` n'a revele aucune ouverture inattendue.

### Gates epic-level pe-epic-11
- aucune ouverture de type nouveau dans `PRODUCT_SCOPE` (les 4 types nécessaires sont déjà ouverts) ; toute exception passe FR40/NFR10 dans le même incrément ;
- la dépublication d'un équipement multi-sensor ne laisse aucun topic discovery secondaire orphelin (hérité de Story 11.1.bis) ;
- gate terrain de clôture epic = comptage des équipements énergie publiés sur la box réelle, périmètre conforme à `backlog-icebox.md §3` ;
- la restitution de valeur runtime est explicitement hors-scope de cet epic (relève de pe-epic-12).

---

## Epic 12 — Restitution d'état runtime Jeedom → Home Assistant : les entités publiées portent leurs valeurs réelles

Capacité produit comblant la régression systémique révélée le 2026-06-18 (entités publiées en discovery mais en état `unknown` faute de chemin de valeur Jeedom → HA). Reprend l'intention des anciennes FR16 « Retour d'état » / FR17 « Synchro temps réel » (legacy `epics.md`), abandonnées entre cycles, dans le formalisme courant. Vague 1 bornée : `sensor` + `binary_sensor`.

### Story 12.1 — Streaming de valeur sensor / binary_sensor (vague 1)
Livrée via PR #123 (`d5b86ce`, correctifs `6abfcf5` et `0a79966`). Le callback PHP, le resolver `resources/daemon/sync/state.py` et la publication MQTT fournissent l'etat initial puis les changements event-driven pour `sensor` et `binary_sensor`, uniquement quand l'entite est effectivement publiee en discovery. Gate terrain PASS le 2026-06-18 : 88 listeners actifs et le capteur eq553 « Tension reseau » expose 238.4 V au lieu de `unknown`; 860 tests verts.

### Story 12.2 — Streaming de valeur switch / button (vague 2)
Livrée via PR #125 (`6e24693`). Le chemin de valeur de 12.1 est etendu aux `switch`; les `button` restent volontairement sans etat readback. Gate terrain PASS le 2026-06-18 : commande switch reelle on/off, eq554 non `unknown`, listeners actifs et non-regression eq553/light/cover. Revue terminee apres correction d'un finding HIGH; 893 tests verts.

### Story 12.3 — Réalignement documentaire post pe-epic-11 / pe-epic-12
Story de maintenance documentaire ajoutée par `sprint-change-proposal-2026-06-22-doc-realignment.md`. Elle ne change aucun comportement produit. Elle réaligne les artefacts BMAD actifs après les merges #127/#128 et la clôture effective des epics 11 et 12 : `active-cycle-manifest.md`, `epics-projection-engine.md`, `sprint-status.yaml`, et les rétrospectives `pe-epic-11` / `pe-epic-12`.

**Acceptance criteria :**

- `active-cycle-manifest.md` indique l'état courant : `pe-epic-10`, `pe-epic-11`, `pe-epic-12` livrés ; dernier SCP = 2026-06-22 ; prochain axe configurable mapping à renuméroter/rebaser avant usage.
- `epics-projection-engine.md` ne décrit plus `11.2`, `11.3`, `12.1`, `12.2` comme réservées, backlog ou à créer.
- Les rétrospectives `pe-epic-11-retro-2026-06-22.md` et `pe-epic-12-retro-2026-06-22.md` existent et citent les preuves terrain/Git principales.
- `sprint-status.yaml` suit la story 12.3 jusqu'à `done`, puis `pe-epic-12` revient à `done`.

### Story 12.4 — Alarme : diffuser l'état vers HA et armer par mode (vague `alarm_control_panel`, FR49, CC-64)
Ajoutée le 2026-11-23 (epic rouvert), règles validées par le porteur du projet le 23/11. État HA `disarmed` / `armed_home` / `armed_away` / `armed_night` / `pending` / `triggered` recalculé depuis Statut (`ALARM_STATE`), Actif (`ALARM_ENABLE_STATE`), Immédiat (logicalId `immediatState` du plugin alarm) et Mode (`ALARM_MODE`), diffusé au sync, à « Publier », à chaque changement, à la naissance de HA et à la reconnexion au broker (CC-08) ; armement par les clés HomeKit `SetModePresent` / `SetModeAbsent` / `SetModeNuit` (lecture seule) ; code de désarmement facultatif (jamais en ligne de commande, journal, topic ni discovery). Fichier `12-4-alarme-etat-et-armement-par-mode.md`.

### Gates epic-level pe-epic-12
- cohérence state ⊆ discovery : 0 `state_topic` publié pour une entité non publiée en discovery ;
- event-driven, aucune source de vérité concurrente à Jeedom (NFR6/NFR13) ;
- vagues bornées et séquencées : vague 1 (12.1) = `sensor` + `binary_sensor` ; vague 2 (12.2) = `switch` + `button` ; domaines suivants (`climate`, …) = vagues ultérieures gouvernées (FR49) ; aucune vague n'ouvre un domaine hors `PRODUCT_SCOPE` ;
- gate terrain de clôture epic = sur la box réelle, les capteurs eq553 ne sont plus en état `unknown` ; non-régression de la discovery existante.

---

## Epic 13 — Energie HA exploitable : statistiques, prises mesureuses et auto-decouverte W/kWh

Nouvel epic ajoute par `sprint-change-proposal-2026-06-30-energy-dashboard-ha.md` approuve le 2026-06-30. Il transforme les capteurs puissance/energie deja presents dans Jeedom en sources exploitables par Home Assistant Energy, sans reouvrir les epics 9/11/12 et sans attendre le futur mapping configurable.

### Story 13.1 — HA Energy metadata pour sensors power/energy
Ajouter les metadonnees HA statistiques aux sensors eligibles : `state_class=measurement` pour la puissance instantanee (`power`, W/kW) et `state_class=total_increasing` pour l'energie cumulative fiable (`energy`, Wh/kWh). La valeur et l'unite Jeedom restent brutes ; aucune conversion n'est faite dans le daemon.

### Story 13.2 — Auto-decouverte par unite W/Wh/kWh pour commandes non taguees
Publier les commandes info numeric non taguees quand leur unite (`W`, `kW`, `Wh`, `kWh`) suffit a etablir une classe HA fiable. Cette story generalise le chemin hors MSunPV sans rendre eligibles les unites ambigues ni contourner les exclusions existantes.

### Story 13.3 — Mesures secondaires sur prises mesureuses commandables
Conserver le switch primaire historique d'une prise commandable et ajouter ses mesures W/Wh/kWh comme sensors secondaires sous le meme device HA. Une seule mesure W doit suffire a creer un sensor secondaire ; les commandes de readback consommees par le switch ne doivent pas etre dupliquees en sensor.

### Story 13.4 — Documentation, versions et handoff produit/terrain
Aligner README, versions et handoff terrain avec le comportement livre : sensors power/energy supportes, limite explicite "pas de conversion W -> kWh dans jeedom2ha", usage attendu de l'integration Riemann/dashboard Energy HA, et convention de version coherente.

### Gates epic-level pe-epic-13
- le workflow BMAD reste strict : `create-story -> dev-story -> code-review` pour chaque story ;
- aucune story de dev n'est creee par l'application du SCP ; la prochaine action est `create-story` sur 13.1 ;
- les entites primaires historiques conservent leurs `unique_id` et `entity_id` attendus ;
- les nouveaux sensors power/energy publies sont utilisables par les statistiques long-terme HA ou par l'integration Riemann ;
- aucune conversion W -> kWh, aucune modification Jeedom, aucun historique retroactif cree par le daemon.

---

## Epic 14 — Parité générique FAN_* -> switch (pompe filtration piscine)

Epic ajouté par `sprint-change-proposal-2026-07-04-fan-switch-parity.md` (correct-course 2026-07-04, signalement ClawBox : eq67/cmd382, plugin pool "Filtration", `generic_type=FAN_STATE`, jamais exporté vers HA). Scope Minor / Direct Adjustment : le composant HA cible (`switch`) est déjà ouvert dans `PRODUCT_SCOPE`, aucune gouvernance FR40/NFR10 supplémentaire à rejouer. Cette section formalise rétroactivement l'epic dans le document de référence (2026-07-05) : l'epic avait été exécuté et clôturé (story 14.1 `done`, gate terrain PASS) sans jamais être formalisé ici, un manquement de process capturé dans la retro `pe-epic-14-retro-2026-07-05.md`.

### Story 14.1 — FAN_STATE on/off : généralisation de la switch family
Généraliser `_group_switch_cmds` (switch.py) et `_switch_readback_cmd_ids` (binary_sensor.py) pour reconnaître dynamiquement une famille `FAN` (`FAN_STATE`/`FAN_ON`/`FAN_OFF`) en plus de `SWITCH`, sans changement de slot registry ni ouverture de nouveau composant HA. Ajouter `FAN_ON`/`FAN_OFF` à la table de routage commande HA → Jeedom.

### Gates epic-level pe-epic-14
- le composant HA cible est déjà ouvert dans `PRODUCT_SCOPE` ("switch") — aucune ouverture FR40/NFR10 à instruire ;
- gate de clôture : eq67/cmd382 publié en switch MQTT HA, état non-`unknown`, zéro régression sur les groupes SWITCH_*/ENERGY_* existants (eq583, eq628) ;
- le gate terrain a révélé un cas non couvert par les tests unitaires initiaux (noms de commande hétérogènes sans préfixe commun) ; correctif "single-trio-per-family" appliqué et re-vérifié avant clôture ;
- **enseignement de gouvernance retenu** : même un changement scope Minor/Direct Adjustment doit être rattaché à une entrée epic formalisée dans ce document, avec retrospective de clôture — pas de bypass de la structure BMAD quel que soit le niveau de scope.

---

## Epic 15 — Visibilité console des capacités daemon (Energy, streaming, FAN)

Epic ajouté par `sprint-change-proposal-2026-07-05-epic-visibilite-console.md`, suite à l'audit de gouvernance du 2026-07-05 (voir `pe-epic-13-retro-2026-07-05.md` et `pe-epic-14-retro-2026-07-05.md`). La console (`desktop/php`, `desktop/js`) n'expose aucune des capacités ajoutées par les epics 12/13/14 côté daemon. Cet epic ne rouvre pas ces epics : il ajoute de la visibilité lecture seule dans la console sur des métadonnées déjà produites (ou à exposer explicitement) par le daemon.

### Story 15.1 — Visibilité Energy state_class en console
Afficher, pour chaque sensor power/energy éligible, son `state_class` (measurement / total_increasing) et son unité résolue (W/kW/Wh/kWh) dans le panneau de diagnostic équipement (`jeedom2ha_scope_summary.js`, `buildEquipmentModel`). Lecture seule, aucun changement de mapping.

### Story 15.2 — Visibilité statut du state streaming runtime
Afficher un indicateur de statut de streaming runtime (publié / en attente / en échec) par équipement ou de manière globale, pour donner une visibilité terrain sur la capacité livrée en epic 12. Lecture seule.

### Story 15.3 — Visibilité parité FAN_* -> switch en console
Indiquer, dans le diagnostic équipement, quand un équipement a été rattaché à la famille `switch` via le fallback générique FAN (`FAN_STATE`/`FAN_ON`/`FAN_OFF`), pour faciliter le diagnostic terrain de cas similaires à eq67 (découvert uniquement en gate terrain, cf. retro epic 14). Lecture seule.

### Gates epic-level pe-epic-15
- le workflow BMAD reste strict : `create-story -> dev-story -> code-review` pour chaque story, avec gate terrain sur box réelle (192.168.1.21) avant clôture, cohérent avec la pratique des epics 11-14 ;
- aucune story de cet epic ne modifie le comportement de mapping, de validation ou de publication existant : lecture seule des métadonnées de diagnostic ;
- si une story nécessite d'ajouter un champ au payload diagnostic daemon (state_class, statut streaming, famille FAN) avant de pouvoir le consommer côté console, ce point doit être cadré explicitement dans la story correspondante lors de `create-story`, sans réouvrir le mapping des epics 12/13/14 ;
- principe directeur permanent (issu des rétrospectives 13/14) : toujours réévaluer l'alignement UI/daemon à chaque nouvelle extension de capacité daemon, même hors AC explicite.

---

### Epic 16 — Le mapping configurable donne la main à l'utilisateur expert sans casser le pipeline explicable ni la config Homebridge existante

**Valeur utilisateur :** L'utilisateur expert peut corriger ou affiner la projection HA d'une commande Jeedom lorsque le moteur automatique est trop prudent ou incomplet, voir explicitement ce que Home Assistant attend pour que l'entité fonctionne, et appliquer une surcharge HA locale sans jamais modifier le `generic_type` Jeedom natif (pour préserver une configuration Homebridge fonctionnelle en parallèle).

**Résultat observable :** Une couche d'overrides optionnelle, versionnée et réversible s'ajoute au-dessus du pipeline automatique, avec une hiérarchie de configuration pièce -> équipement -> commande inspirée de Homebridge. Pour chaque commande, l'utilisateur voit le `generic_type` Jeedom actuel, l'attendu Home Assistant pour le composant visé, et une proposition automatique si aucun `generic_type` n'est configuré. Aucun override ne publie une projection HA structurellement invalide, et aucun override HA ne réécrit le `generic_type` Jeedom natif.

**FRs couverts :** FR23, FR24, FR25, FR31, FR40, FR44, FR45

**ARs clés :** AR3, AR6, AR11, AR13, D6/D11 à préciser

**NFRs directement adressés :** NFR4, NFR10, NFR11, NFR12

**Absorbe :** `backlog-icebox.md` §1 (drill-down commande par commande) — même hiérarchie niveau 4, traité en lecture seule dans Story 16.4 avant capacité d'édition.

**Invariants à porter en stories :**
- un override ne contourne jamais la validation HA obligatoire ;
- un override HA ne réécrit jamais le `generic_type` Jeedom natif — la surcharge vit au niveau du pipeline jeedom2ha uniquement ;
- la décision native du moteur reste visible dans le diagnostic, avec l'attendu HA affiché par commande ;
- tout override est réversible et traçable (`override_*`) ;
- le schéma d'override est versionné dès la première story ;
- 16a livre un backend testable sans UI riche ;
- 16b ne démarre qu'après stabilisation du contrat backend, et absorbe le drill-down commande en lecture seule avant l'édition.

### Story 16.0 : Préfixe d'architecture — contrat d'override double granularité, points d'injection et limites

En tant que mainteneur,
je veux formaliser les types d'overrides autorisés (dont la distinction override Jeedom vs override HA local), leurs points d'injection dans le pipeline et leurs limites,
afin de garantir que la configuration utilisateur ne casse ni la validation HA, ni le diagnostic, ni une configuration Homebridge existante.

**Acceptance Criteria :**

**Given** le pipeline canonique à 5 étapes
**When** la story est exécutée
**Then** les types d'overrides autorisés sont listés et bornés (éligibilité, candidat mapping, décision, métadata)
**And** un override HA local est explicitement distingué d'une modification du `generic_type` Jeedom natif — cette dernière reste hors scope et interdite
**And** l'interdiction de publier une projection invalide est documentée comme invariant bloquant

**Given** un override de mapping ou de décision
**When** son point d'injection est décrit
**Then** le document d'architecture précise l'ordre d'application par rapport au mapping automatique, à `validate_projection()` et à `decide_publication()`
**And** le format du schéma JSON v1 est tranché ou renvoyé vers une décision explicite de Story 16.1

**Dev notes :**
- story préfixe obligatoire avant toute implémentation 16a
- cite `sprint-change-proposal-2026-07-06-mapping-configurable.md`

---

### Story 16.1 : Persistance backend du schéma d'overrides v1

En tant qu'utilisateur expert,
je veux que mes overrides soient persistants, exportables et associés à des IDs Jeedom stables,
afin de conserver mes choix lors des resyncs, upgrades et renommages.

**Acceptance Criteria :**

**Given** un override valide
**When** il est sauvegardé
**Then** il est stocké selon un schéma JSON v1 documenté, référencé par `eqLogic.id`/`cmd.id`
**And** le schéma ne modifie jamais le `generic_type` Jeedom natif — l'override HA vit dans une structure séparée
**And** le stockage ne crée pas de table SQL custom

**Given** un import ou une migration de schéma
**When** le schéma est invalide ou trop récent
**Then** le backend refuse l'application de l'override avec un diagnostic explicite
**And** aucun publish MQTT n'est déclenché par l'import seul

**Dev notes :**
- 16a backend-first ; l'édition manuelle JSON peut suffire au premier incrément si documentée
- export/import minimal requis avant UI riche

---

### Story 16.2 : Table "attendu Home Assistant par commande" et application backend des overrides de mapping candidat

En tant qu'utilisateur expert,
je veux voir ce que Home Assistant attend pour chaque commande et pouvoir forcer un candidat HA ou mapper explicitement certaines commandes,
afin de résoudre un cas que le moteur automatique ne peut pas inférer correctement, et de comprendre pourquoi.

**Acceptance Criteria :**

**Given** une commande Jeedom, mappée ou non
**When** le backend résout son "attendu HA"
**Then** il expose, en lecture, le(s) composant(s) HA et `generic_type` compatibles pour cette commande, dérivés de `ha-projection-reference.yaml`
**And** si la commande n'a aucun `generic_type` configuré, une proposition automatique est calculée à partir du moteur de mapping existant

**Given** un équipement éligible avec override de mapping
**When** le pipeline exécute l'étape de mapping
**Then** le moteur conserve le candidat natif
**And** applique le candidat surchargé avant validation HA
**And** trace la source `override_*` dans le résultat de diagnostic, sans jamais réécrire le `generic_type` Jeedom natif

**Given** un override qui produit un candidat HA invalide
**When** `validate_projection()` s'exécute
**Then** la validation HA échoue explicitement
**And** la publication reste interdite
**And** la cause indique que l'override est invalide sans masquer la décision native

**Dev notes :**
- golden corpus obligatoire : cas nominal, cas invalide, cas "proposition auto", non-régression sans override
- aucun bypass de `validate_projection()`
- source de vérité pour l'attendu HA = `ha-projection-reference.md`/`.yaml`, jamais une table dupliquée en dur

---

### Story 16.3 : Overrides de publication et exclusion explicite

En tant qu'utilisateur expert,
je veux exclure un équipement ou une commande, ou autoriser une publication dont la projection est valide mais bloquée par une politique produit,
afin de reprendre la main sans confondre ce choix avec une réussite automatique.

**Acceptance Criteria :**

**Given** un équipement ou une commande exclu par override utilisateur
**When** le pipeline évalue l'éligibilité ou la décision
**Then** l'exclusion est prioritaire, lisible et réversible
**And** le diagnostic signale l'origine utilisateur de l'exclusion

**Given** un équipement dont la projection HA est valide mais dont la confiance est faible ou la politique produit bloque la publication
**When** un override autorise la publication
**Then** `projection_validity.is_valid == true` reste une condition obligatoire
**And** la décision finale indique explicitement qu'elle vient d'un override

**Dev notes :**
- "forcer publication" signifie "forcer la décision après validation HA réussie", jamais publier un payload invalide

---

### Story 16.4 : Diagnostic override-aware avec drill-down commande par commande (absorbe backlog-icebox §1)

En tant qu'utilisateur,
je veux déplier un équipement pour voir, commande par commande, le `generic_type` Jeedom actuel, l'attendu Home Assistant, la décision native et l'éventuelle surcharge,
afin de comprendre et maintenir mes choix avec la granularité fine demandée par `backlog-icebox.md` §1.

**Acceptance Criteria :**

**Given** un équipement publié
**When** l'utilisateur déplie le drill-down commande
**Then** il voit, pour chaque commande retenue ou rejetée : le `generic_type` Jeedom, l'attendu HA, et la décision de mapping — en lecture seule pour les commandes non surchargées
**And** ce niveau 4 (`pièce -> équipement -> commande`) ne pollue pas l'Epic 2 (santé du pont) ni ne modifie les statuts Epic 3 (niveau équipement), conformément aux garde-fous `backlog-icebox.md` §1

**Given** un équipement avec override appliqué
**When** l'utilisateur consulte le diagnostic
**Then** il voit la décision native et la décision surchargée
**And** le diagnostic conserve une cause principale canonique
**And** les champs ajoutés sont additifs et compatibles avec le contrat 4D

**Given** un override sans remédiation utilisateur directe
**When** la traduction `cause_label` / `cause_action` est construite
**Then** la règle Epic 6 "no faux CTA" reste appliquée

**Dev notes :**
- centraliser les traductions dans `cause_mapping.py`
- le drill-down reste lecture seule tant que 16b (édition) n'est pas livré
- garde-fous `backlog-icebox.md` §1 à reporter explicitement dans cette story lors de `create-story`
- **Rappel SCP 2026-07-07 (Story 16.3)** : le diagnostic override-aware doit consommer exactement les reason_codes actés en 16.3 — `publication_excluded_eqlogic` / `publication_excluded_command` / `publication_forced` (`reason_details.publication_override_applied`/`override_source`/`underlying_confidence`) — sans en introduire de nouveaux qui recouvriraient la même sémantique. Réf. `_bmad-output/planning-artifacts/sprint-change-proposal-2026-07-07-16-3-overrides-schema.md`.

---

### Story 16.5 : UI Jeedom de configuration par équipement, inspirée Homebridge

En tant qu'utilisateur expert,
je veux configurer un override depuis une surface Jeedom dédiée organisée par pièce comme Homebridge, avec l'attendu HA visible par commande,
afin de ne pas modifier le JSON à la main et de savoir quel `generic_type` choisir pour que l'entité fonctionne — ce que Homebridge lui-même ne montre pas.

**Acceptance Criteria :**

**Given** la surface de configuration avancée
**When** l'utilisateur l'ouvre
**Then** elle utilise l'UI native Jeedom sans framework front externe
**And** elle présente une arborescence pièce -> équipement -> commande (reprenant le classement par pièce de Homebridge)
**And** pour chaque commande, elle affiche côte à côte le `generic_type` Jeedom actuel et l'attendu Home Assistant pour le composant visé
**And** pour une commande sans `generic_type`, elle affiche la proposition automatique calculée en Story 16.2
**And** elle permet de revenir au mode automatique par équipement ou par commande

**Given** une modification d'override HA local depuis l'UI
**When** l'utilisateur sauvegarde
**Then** le backend valide le schéma et la projection avant toute application effective
**And** le `generic_type` Jeedom natif n'est jamais modifié par cette action
**And** les erreurs de validation HA sont visibles

**Dev notes :**
- 16b ne démarre qu'après stabilisation du contrat backend 16a
- définir une stratégie de test front minimale avant implémentation
- inspiration Homebridge pour le classement par pièce uniquement — corriger explicitement son défaut identifié (absence de visibilité sur l'attendu HomeKit/HA)

---

### Story 16.6 : Preview / dry-run avant application

En tant qu'utilisateur expert,
je veux prévisualiser l'effet d'un override avant de l'appliquer,
afin d'éviter de polluer Home Assistant avec une configuration approximative.

**Acceptance Criteria :**

**Given** un override en cours d'édition
**When** l'utilisateur demande une preview
**Then** le backend retourne le résultat "auto" et le résultat "avec override"
**And** aucune publication MQTT n'est déclenchée pendant le dry-run
**And** les erreurs de validation HA sont visibles avant sauvegarde

**Given** un export support
**When** un override est impliqué
**Then** l'export inclut les raisons de refus et la trace de preview utile au support

---

### Story 16.7 : Gate terrain et profils partageables

En tant que mainteneur,
je veux valider les overrides sur un corpus terrain et préparer l'export/import de profils,
afin de transformer la configurabilité en avantage marketplace durable, en cohérence avec le classement par pièce hérité de Homebridge.

**Acceptance Criteria :**

**Given** la vague 16a/16b implémentée
**When** le gate terrain est exécuté
**Then** au moins trois familles d'équipements réelles sont validées avec overrides HA locaux, retour auto et diagnostic drill-down commande
**And** le corpus inclut au moins un cas d'override invalide correctement refusé
**And** au moins un cas démontre qu'un override HA n'a pas modifié le `generic_type` Jeedom natif (non-régression Homebridge)

**Given** un profil exporté
**When** il est partagé ou importé
**Then** il est anonymisable et ne contient pas de secret
**And** son format reste compatible avec le schéma versionné

**Dev notes :**
- les profils partageables sont un objectif de croissance ; ne pas bloquer 16a si le partage communautaire est trop large
- documentation utilisateur FR requise avant closeout epic

---

### Gates epic-level pe-epic-16

- Story 16.0 est obligatoire avant toute implémentation d'override.
- Aucun override ne contourne `validate_projection()`.
- Aucun override HA ne modifie le `generic_type` Jeedom natif (non-régression Homebridge garantie).
- Le schéma d'override est versionné dès le premier incrément.
- Le diagnostic conserve la décision native, trace l'override de façon additive, et affiche l'attendu HA par commande.
- 16a backend testable précède 16b UI Jeedom.
- Le mode automatique reste le comportement par défaut.
- Le drill-down commande par commande (`backlog-icebox.md` §1) est livré en lecture seule dans Story 16.4 avant toute capacité d'édition en 16b.

---

### Epic 17 — Cadrage de l'ouverture gouvernée de `number` et `select` (consigne / mode) sans ouverture cosmétique

**Valeur utilisateur :** décider explicitement, preuve à l'appui, si les deux derniers composants HA connus et validables mais non gouvernés (`number`, `select`) doivent être ouverts dans `PRODUCT_SCOPE`, plutôt que les ouvrir « parce qu'ils sont registrés ». Cet epic protège la promesse de gouvernance FR40/NFR10 : un composant ne s'ouvre que si un besoin réel de consigne (`number`) ou de mode distinct (`select`) est prouvé par un `generic_type` de la **taxonomie Jeedom universelle** (`resources/daemon/mapping/registry.py`) non déjà couvert par les types ouverts — **indépendamment du corpus de la box du mainteneur** : jeedom2ha est distribué sur le Jeedom Market, donc « réel » = « présent dans le catalogue `generic_type` », pas « présent sur ma box ».

**Résultat observable :** deux stories de cadrage classent chaque cas candidat (`déjà couvert par composition de types existants` / `justifie une ouverture gouvernée` / `pas de besoin réel prouvé → report`) et, lorsqu'une ouverture est justifiée, produisent un handoff précis (équipement cible, `generic_type`, cas nominal + cas d'échec `validate_projection()` à écrire, test de non-régression 4D) vers une future story d'ouverture ou un correct-course. Aucune de ces stories ne modifie `PRODUCT_SCOPE`, le mapping, la validation ou la publication.

**FRs couverts :** FR40 (gouvernance d'ouverture)

**ARs clés :** AR6 (registre 3 états), AR13 (ouverture sous 3 conditions dans le même incrément)

**NFRs directement adressés :** NFR10

**Origine :** demande Alexandre 2026-07-07 après audit des composants HA non gouvernés (`number`, `select` présents dans `HA_COMPONENT_REGISTRY`, absents de `PRODUCT_SCOPE`). Reprend le garde-fou explicite de la Story 10.4 (`number`/`select` ne s'introduisent que si un besoin réel de consigne/mode est prouvé). Voir `sprint-change-proposal-2026-07-07-cadrage-number-select.md`.

**Invariants à porter en stories :**
- stories de cadrage uniquement — aucune ouverture effective de `PRODUCT_SCOPE`, aucune modification de mapping/validation/publication ;
- **driver de classement = taxonomie `generic_type` Jeedom (universelle, `resources/daemon/mapping/registry.py`)**, jamais le corpus d'une box particulière ; le garde-fou 10.4 interdit l'ouverture *cosmétique* (aucun `generic_type` réel), pas l'ouverture *anticipée* d'un `generic_type` réel absent de la box du mainteneur ;
- toute ouverture effective décidée par une story reste un incrément séparé portant, dans le même incrément, les 3 preuves FR40/NFR10 (entrée `HA_COMPONENT_REGISTRY` déjà présente + cas nominal et cas d'échec `validate_projection()` + non-régression du contrat 4D), **écrites sur fixtures synthétiques — box réelle non requise** ;
- aucun `generic_type` Jeedom natif n'est modifié ;
- `ha-projection-reference.md`/`.yaml` reste la source-of-truth des contraintes HA.

### Story 17.1 : Cadrage de l'ouverture de `number` (consigne) sans ouverture effective

En tant que mainteneur,
je veux déterminer si un besoin réel de consigne isolée justifie l'ouverture gouvernée de `number`, en identifiant les équipements Jeedom et `generic_type` candidats et en précisant les preuves FR40/NFR10 nécessaires,
afin de ne pas ouvrir un composant HA à vide et de ne pas confondre parité technique et promesse produit.

**Acceptance Criteria :**

**Given** le registre HA (où `number` est déjà `connu` et `validable` : `required_fields = command_topic, platform, availability` ; `required_capabilities = has_command`) mais absent de `PRODUCT_SCOPE`
**When** la story est exécutée
**Then** chaque cas candidat « consigne » identifié est classé dans l'une des catégories : `déjà suffisamment couvert par composition de types existants` ; `justifie une ouverture gouvernée number` ; `pas de besoin réel prouvé → report`

**Given** un cas classé `déjà suffisamment couvert`
**When** la story est close
**Then** la justification cite les entités HA déjà suffisantes (ex. `climate` pour une consigne de thermostat, `sensor` pour une valeur en lecture seule, `switch`)
**And** aucune nouvelle promesse UX n'est ajoutée
**And** `PRODUCT_SCOPE` n'est pas modifié

**Given** un cas classé `justifie une ouverture gouvernée number`
**When** la story est close
**Then** elle ne force pas cette ouverture dans `pe-epic-17`
**And** elle produit un handoff clair vers une future story d'ouverture ou un correct-course, précisant : le `generic_type` Jeedom cible (taxonomie universelle), le cas nominal + le cas d'échec `validate_projection()` à écrire (sur fixtures synthétiques, box réelle non requise), et le test de non-régression du contrat 4D — les 3 conditions AR13/FR40/NFR10 à livrer dans le même incrément

**Given** un cas classé `pas de besoin réel prouvé`
**When** la story est close
**Then** la justification cite l'absence de `generic_type` Jeedom (catalogue universel) portant une consigne isolée (température de consigne autonome, niveau, volume, position numérique) non déjà couverte par un type ouvert — et non l'absence sur une box particulière

**Dev notes :**
- story de cadrage, pas d'ouverture automatique (modèle Story 10.4)
- `number` est déjà présent dans `HA_COMPONENT_REGISTRY` — l'ouverture éventuelle ne rejoue que les preuves FR40/NFR10, pas la définition du composant
- garde-fou `epics-projection-engine.md` (Dev notes Story 10.4) : le besoin réel de consigne doit être prouvé
- source des contraintes HA : `ha-projection-reference.md` / `.yaml`, jamais une table dupliquée
- aucune modification du `generic_type` Jeedom natif ; aucune ouverture cosmétique
- cite `sprint-change-proposal-2026-07-07-cadrage-number-select.md`

---

### Story 17.2 : Cadrage de l'ouverture de `select` (mode) sans ouverture effective

En tant que mainteneur,
je veux déterminer si un besoin réel de mode distinct (liste d'options) justifie l'ouverture gouvernée de `select`, en identifiant les équipements Jeedom et `generic_type` candidats et en précisant les preuves FR40/NFR10 nécessaires,
afin de ne pas ouvrir un composant HA à vide et de ne pas confondre parité technique et promesse produit.

**Acceptance Criteria :**

**Given** le registre HA (où `select` est déjà `connu` et `validable` : `required_fields = command_topic, options, platform, availability` ; `required_capabilities = has_command, has_options`) mais absent de `PRODUCT_SCOPE`
**When** la story est exécutée
**Then** chaque cas candidat « mode » identifié est classé dans l'une des catégories : `déjà suffisamment couvert par composition de types existants` ; `justifie une ouverture gouvernée select` ; `pas de besoin réel prouvé → report`

**Given** un cas classé `déjà suffisamment couvert`
**When** la story est close
**Then** la justification cite les entités HA déjà suffisantes (ex. le mode HVAC porté par `climate`, un `switch` par état, un `sensor` de mode en lecture seule)
**And** aucune nouvelle promesse UX n'est ajoutée
**And** `PRODUCT_SCOPE` n'est pas modifié

**Given** un cas classé `justifie une ouverture gouvernée select`
**When** la story est close
**Then** elle ne force pas cette ouverture dans `pe-epic-17`
**And** elle produit un handoff clair vers une future story d'ouverture ou un correct-course, précisant : le `generic_type` Jeedom cible (taxonomie universelle), la source des `options` du `select`, le cas nominal + le cas d'échec `validate_projection()` (notamment l'absence de `has_options`) à écrire (sur fixtures synthétiques, box réelle non requise), et le test de non-régression du contrat 4D — les 3 conditions AR13/FR40/NFR10 à livrer dans le même incrément

**Given** un cas classé `pas de besoin réel prouvé`
**When** la story est close
**Then** la justification cite l'absence de `generic_type` Jeedom (catalogue universel) portant une liste de modes discrets non déjà couverte par un type ouvert (ex. modes déjà exposés via `climate`, ou états déjà couverts par `switch`/`sensor`)

**Dev notes :**
- story de cadrage, pas d'ouverture automatique (modèle Story 10.4)
- `select` est déjà présent dans `HA_COMPONENT_REGISTRY` — l'ouverture éventuelle ne rejoue que les preuves FR40/NFR10 ; la capability `has_options` est spécifique et doit avoir une source d'options claire (liste de modes Jeedom)
- garde-fou `epics-projection-engine.md` (Dev notes Story 10.4) : le besoin réel de mode distinct doit être prouvé
- source des contraintes HA : `ha-projection-reference.md` / `.yaml`, jamais une table dupliquée
- aucune modification du `generic_type` Jeedom natif ; aucune ouverture cosmétique
- cite `sprint-change-proposal-2026-07-07-cadrage-number-select.md`

---

### Gates epic-level pe-epic-17

- stories de cadrage uniquement — aucune modification de `PRODUCT_SCOPE`, de mapping, de validation ou de publication ;
- workflow BMAD strict `create-story -> dev-story -> code-review` pour chaque story ;
- aucune ouverture effective de `number` ou `select` n'est autorisée dans cet epic : toute ouverture décidée fait l'objet d'un incrément séparé portant les 3 preuves FR40/NFR10 dans le même incrément (entrée registre déjà présente + cas nominal/échec `validate_projection()` + non-régression 4D) ;
- `ha-projection-reference.md` reste citée ligne de preuve par ligne de preuve pour toute contrainte HA ;
- pas de gate terrain disruptif requis (cadrage documentaire) ; toute inspection du corpus réel reste en lecture seule ;
- chaque story se conclut par un statut explicite de classement par cas (`couvert via type existant`, `justifie ouverture`, `pas de besoin prouvé / report`).

---

### Epic 18 — Couverture générique des domaines HA manquants (fan, lock, siren, valve, event)

**Statut :** `backlog` — ajouté par correct-course 2026-07-17 (`sprint-change-proposal-2026-07-17-couverture-domaines-ha.md`).

**Correct-course documentaire du 2026-11-13 :** l'epic reste `backlog`. 18.2 (`lock`) et 18.4 (`valve`) sont **superseded** par 24.9 et 24.8 (décision Q9 A d'Alexandre du 2026-10-12) ; 18.1 (`fan`) est **neutralisée** par 24.6 tant qu'aucun ventilateur à vitesse n'existe (les `FAN_*` sans vitesse restent `switch`, reprise sur l'alerte `fan_speed_present` de l'export). Restent à traiter : 18.0, 18.3 (`siren`), 18.5 (`event`).

**Objectif :** projeter vers Home Assistant tous les domaines d'entités porteurs d'une intention utilisateur claire mais aujourd'hui non couverts — `fan`, `lock`, `siren`, `valve`, `event` — pour que le plugin soit **générique** : le mapping le plus large et le plus logique possible, indépendamment de toute installation particulière.

**Référentiel autoritaire :** le catalogue fermé des `generic_type` = **Jeedom core ∪ plugin Homebridge** (`NebzHB/homebridge-jeedom`). Le core (`core/config/jeedom.config.php`) ne définit ni `FAN_STATE/ON/OFF`, ni `SWITCH_STATE/ON/OFF`, ni `VALVE_*` ; ces familles proviennent du plugin Homebridge, qui étend le référentiel pour coller aux types d'accessoires HomeKit.

**Invariants transverses (règle « les 2 plugins coexistent ») :**
- jeedom2ha **consomme** le `generic_type` posé (y compris par Homebridge) comme signal d'intention et **ne le modifie jamais** — une configuration faite pour Homebridge n'est jamais cassée ;
- la couche d'override `pe-epic-16` (`data/ha_overrides.json`) reste le **point de contrôle final** de l'utilisateur (ex. forcer un `FAN_*` en `switch` dans HA tout en le gardant `fan` pour HomeKit) ;
- toute ouverture de domaine respecte AR13/FR40/NFR10 : entrée `HA_COMPONENT_REGISTRY` + cas nominal + cas d'échec `validate_projection()` + non-régression du contrat 4D, **dans le même incrément** ;
- source des contraintes HA : `ha-projection-reference.md` / `.yaml`, jamais une table dupliquée.

**Stories :**

- **Story 18.0 — Préfixe : gel du référentiel dual-source et matrice de couverture.** Documentaire (modèle Story 10.0). Fige la matrice canonique `generic_type (core ∪ Homebridge) → domaine HA → contraintes HA` pour les 5 domaines de l'epic, et verrouille le périmètre + les exclusions. Aucune modification de code, de mapping ou de scope.
- **Story 18.1 — Ouverture gouvernée `fan`.** `FAN_STATE/ON/OFF` (Homebridge) + `FAN_SPEED*`/`ROTATION*` (core, vitesse variable → `percentage_command_topic`). **Étend `pe-epic-14`** : `FAN_*` est projeté par défaut en `fan` (plus en `switch`) ; l'override `pe-epic-16` permet de forcer `switch` dans HA ; non-régression stricte de `SWITCH_*`/`ENERGY_*`. Première de la séquence d'ouvertures.
- **Story 18.2 — Ouverture gouvernée `lock`.** `LOCK_STATE/OPEN/CLOSE` (core Security). Retrait de l'exclusion `_ANTI_SWITCH` correspondante au profit du nouveau mapper dédié.
- **Story 18.3 — Ouverture gouvernée `siren`.** `SIREN_STATE/ON/OFF`. Idem : sortie du `_ANTI_SWITCH`/`fallback` vers un mapper `siren`.
- **Story 18.4 — Ouverture gouvernée `valve`.** `VALVE_*`, `FAUCET_*`, `IRRIG_*` (Homebridge) → domaine HA `valve`.
- **Story 18.5 — Ouverture gouvernée `event`.** `SWITCH_STATELESS_SINGLE/DOUBLE/LONG/ALLINONE` (Homebridge, impulsions sans état) → domaine HA `event`.

**Hors périmètre (décision Alexandre 2026-07-17) :** `media_player` (`VOLUME`, `SPEAKER_MUTE_*`, `MEDIA_*`) est **reporté** vers un epic futur dédié — capabilities riches (volume, sources, transport) qui justifient un cadrage séparé. `number`/`select` restent traités par `pe-epic-17`.

**Dev notes :**
- chaque domaine partage la même mécanique : nouveau mapper on/off/state + builder discovery + entrée `HA_COMPONENT_REGISTRY` + règle `validate_projection` (nominal + échec) + retrait éventuel de `_ANTI_SWITCH`/`_SWITCH_CMD_FAMILIES` ;
- le dispatch registry-driven (`pe-epic-8`) absorbe les nouveaux mappers/publishers sans refonte d'architecture ;
- ordre d'exécution : `18-0` (préfixe) → `18-1 fan` → `lock`/`siren`/`valve`/`event` ;
- workflow BMAD strict `create-story -> dev-story -> code-review` par story.

### Gates epic-level pe-epic-18

- pour chaque domaine ouvert : entrée registre + mapper + cas nominal/échec `validate_projection()` + non-régression 4D **et** `SWITCH_*`/`ENERGY_*` livrés dans le même incrément ;
- au moins un cas représentatif par domaine publié en MQTT HA, état non-unknown, prouvé par gate terrain ;
- aucune modification des `generic_type` Jeedom natifs ni de la config Homebridge (lecture seule vérifiée) ;
- compatibilité de chaque nouveau domaine avec la couche d'override `pe-epic-16` (le domaine reste redirigeable) ;
- `ha-projection-reference.md` citée ligne de preuve par ligne de preuve pour toute contrainte HA.

### Epic 19 — Étape 3 : contrat de décision unifié (`CommandDecision` / `evaluate_equipment`)

**Statut :** `done` — clos le 2026-10-01 (7/7 stories `done`, gates epic-level tenus, rétrospective `pe-epic-19-retro-2026-10-01.md`). Cadrage documentaire 2026-09-27, à la demande directe du mainteneur (pas de sprint-change-proposal dédié : contenu purement architectural/documentaire, aucune ouverture `PRODUCT_SCOPE`, aucun nouveau FR/NFR).

**Origine :** le pipeline compte aujourd'hui **4 points d'appel indépendants** qui recalculent chacun une décision de publication de façon divergente : le sync (`_do_handle_action_sync` → `decide_publication` dans `resources/daemon/models/decide_publication.py`), la surface de navigation par pièce (`_build_mapping_override_tree`, Story 16.8), l'aperçu à blanc (`_handle_overrides_preview`), et le bouton "Publier" (`_should_attempt_publish`). Ces divergences produisent des bugs constatés en production :
- **CC-03** : la surface par pièce affiche "sera publié" pour des équipements en réalité exclus, car elle ne revérifie pas l'éligibilité déjà calculée par le sync.
- **CC-18** : le bouton "Publier" refuse la confiance `sure_mapping` que le sync accepte, et à l'inverse tente de publier des équipements exclus par override utilisateur.
- **CC-19** : le bouton « revenir au mode automatique (tout l'équipement) » doit effacer tous les overrides de l'équipement : `remove_override` pour chaque clé `eq_id:cmd_id`, puis `remove_equipment_override`.
- **CC-04** : partiellement fermé. Volet contrat : décision canonique par commande (19-0 AC1) et deux temporalités (19-3 AC6). Volet UI (jargon, gabarit, surface unique) : étape 4.
- **CC-14 P1** (parité simulation/sync + pas de silence) : fermé par 19-0 AC1 + 19-3 AC7 + 19-4 AC7 ; P0 fait à l'étape 1 ; P2 hors périmètre.

**Valeur utilisateur :** un équipement a **une seule vérité de publication**, quel que soit l'écran ou le point d'entrée consulté (sync, navigation par pièce, aperçu, bouton "Publier") — fini les affichages contradictoires entre la console de diagnostic et l'état réel publié.

**Résultat observable :** une fonction pure `evaluate_equipment()`, alimentée par un résultat d'éligibilité déjà calculé (jamais recalculé en interne), une politique de confiance, les overrides persistés (+ overrides proposés en option, fusion unique) et un registre de mappeurs injectable, produit une décision principale, des décisions secondaires, et une `CommandDecision` par `cmd_id` (y compris les commandes non couvertes, avec leur raison) — sans jamais muter les objets d'entrée. Les 4 points d'appel du pipeline consomment cette même fonction.

**Invariants concernés (I1-I7, I11) :**
- **I1-I7** : invariants déjà en usage dans `decide_publication()` (cf. Story 16.3, `_bmad-output/planning-artifacts/pipeline-contract.md`) — I2 (projection invalide ⇒ jamais publié, même avec override), I4 (le premier échec dans l'ordre des niveaux 1→2→2b→3→4 de `decide_publication()` est la cause retenue, jamais écrasée par un niveau aval), I6 (`reason` toujours non-null), I7 (`decide_publication`/`evaluate_equipment` ne contiennent aucune logique MQTT/broker/cache).
- **I11 (nouveau, découvert dans ce chantier — numéroté I11 pour éviter toute collision avec l'I8 déjà défini dans `pipeline-contract.md`, "PRODUCT_SCOPE ⊆ HA_COMPONENT_REGISTRY.keys()")** : publié ⇒ état streamé ET commandes routées. Aujourd'hui violé : `resources/daemon/sync/state.py` (`StateSynchronizer.list_state_targets`, filtre `should_publish` l.154 ; `_resolve_state_target`, l.263) et `resources/daemon/sync/command.py` (`CommandSynchronizer._resolve_runtime_target`, filtre `should_publish` l.201) filtrent le state-streaming et le routage de commandes sur la décision du **principal** uniquement — un secondaire publié sous un principal refusé devient une entité HA sans état ni commande. Décision actée : **découplage** (chaque candidat/secondaire a sa propre décision ; `state.py`/`command.py` itèrent sur la décision par candidat, jamais sur celle du principal) — pas de couplage forcé, pour ne pas régresser le pattern "metering plug" (secondaires indépendants du type du principal, cf. `test_story_13_3_metering_plug_secondary_sensors.py`).

**Règle de scope actée :** `published_scope` (résolu par `resolve_published_scope`) reste un **filtre après décision**, jamais un critère d'entrée de `evaluate_equipment()`. État constaté aujourd'hui (vérifié dans `http_server.py`) : le filtre d'appartenance au scope réellement utilisé pour décider une inclusion est `_scope_entry_is_included` (l.448-457) — il n'est appelé **que** par le bouton "Publier" (l.3310), jamais par le sync. `_apply_pending_scope_flags` (l.630+, appelé après coup en l.1726/3254/3449) ne filtre rien : il se contente d'enrichir les indicateurs de changements en attente sur la structure `published_scope` déjà décidée. Il n'existe donc **pas encore** de fonction de filtre de scope partagée entre le sync et "Publier" — c'est précisément ce que cette convergence doit établir (Story 19.4) : une seule fonction de filtre (`_scope_entry_is_included` ou son successeur), appelée par les deux points d'entrée (aucune interface n'écrit aujourd'hui d'état de scope explicite, donc l'effet observable de cette règle reste nul tant qu'aucun scope explicite n'est positionné — à constater, pas supposer).

**Règle "Publier" actée :** mini-sync — réévalue avec les entrées courantes (overrides persistés à cet instant, politique stockée), écrit la nouvelle décision dans `app["publications"]`, et **dépublie explicitement** ce qui passe de publié à refusé (symétrique au nettoyage déjà fait au sync pour les équipements disparus) — jamais un simple ajout.

**Ordre de dépendance (obligatoire) :** `19.0 (A)` → `19.1 (B1)` → `19.2 (B2)` → `19.3 (C)` → `19.4 (D)`. B1 doit être prouvé **avant** B2 : le refactoring sans changement de comportement (sync migré vers le contrat) doit être validé séparément du changement de comportement I11 (découplage state/command) — ne jamais mélanger les deux preuves dans une même story.

**Stories :**

- **Story 19.0 (A) — Contrat pur `CommandDecision` / `evaluate_equipment()`.** Fonction pure uniquement, aucun branchement dans le pipeline. Pas de preuve terrain (rien n'est encore appelé en production) — tests unitaires + harnais de parité seuls.
- **Story 19.1 (B1) — Sync migré vers `evaluate_equipment()`, sans changement de comportement.** Le sync (`decide_publication` actuel) est remplacé par un appel à `evaluate_equipment()` à comportement strictement identique. Preuve terrain par outil de parité en lecture seule (à écrire dans cette story).
- **Story 19.2 (B2) — Découplage I11 dans `state.py`/`command.py`.** Chaque candidat/secondaire publié reçoit son état MQTT et voit ses commandes routées, indépendamment de la décision du principal.
- **Story 19.3 (C) — Surface pièce / aperçu branchés sur le contrat (CC-03, CC-19).** La navigation par pièce et l'aperçu à blanc consomment `evaluate_equipment()` au lieu de recalculer leur propre logique ; le bouton « revenir au mode automatique » efface tous les overrides de l'équipement. Passe par le statut `ready-for-UX-validation` (preuve par clic réel dans l'UI Jeedom).
- **Story 19.4 (D) — "Publier" en mini-sync (CC-18).** Le bouton "Publier" réévalue via `evaluate_equipment()`, applique le filtre de scope réel (`_scope_entry_is_included`, jusqu'ici propre à "Publier" et non partagé avec le sync), et dépublie explicitement ce qui devient refusé.
- **Story 19.5 (E) — Publier l'état initial avec la valeur courante au clic « Publier » (CC-29).** Ajoutée par correct-course, approuvée par Alexandre le 2026-09-29 à 23:46 (`sprint-change-proposal-2026-09-29-cc29-publier-etat-initial.md`). Une entité publiée pour la première fois par « Publier » reste `unknown` dans HA jusqu'à son premier changement d'état, et après « Suppr. » puis « Republier » HA relit un état retenu éventuellement périmé (le sync publie l'état initial via `publish_initial_states`, Story 12.1 ; « Publier » ne le fait pas, choix documenté dans la Story 19.4). Le relais PHP (`core/ajax/jeedom2ha.ajax.php`) lit la valeur courante des commandes au clic (`getCache('value', null)`) et l'ajoute au payload ; le démon publie l'état initial pour « Publier » comme pour le sync, sans jamais publier de valeur périmée (seules les valeurs du clic, jamais la topologie du dernier sync ; absence de valeur ⇒ aucun état ; un évènement reçu pendant le clic l'emporte). Parcours complet, `ready-for-UX-validation` avant `done` (`core/ajax/` modifié).
- **Story 19.6 (F) — Durée des actions HA bornée pour les grands parcs (CC-32).** Ajoutée par correct-course (`sprint-change-proposal-2026-09-30-cc32-duree-action-ha.md`), GO d'Alexandre le 2026-09-30 à 11:20. Option (a) (budgets proportionnels au parc) **abandonnée** après quatre tours de revue Codex (PR #188) ayant chacun rouvert un trou dans la lecture externe de N ; **option (b′) retenue** par ClaudeBox (dans le cadre du même GO, UX inchangée) : budget fixe côté relais/client, échéance transmise au démon qui plafonne le total de son propre lissage `_action_delay` (Décision 8 de `epic-5-lifecycle-matrix.md`), sans deviner N ni estimer son travail. Dans l'enveloppe de taille supportée, mesurée et déclarée (AC7 de la story), le budget fixe évite le dépassement du relais PHP (`core/ajax/jeedom2ha.ajax.php:764`) qui ferait sauter le réalignement des écouteurs (AC11 de la Story 19.5) ; au-delà, le message juste d'AC5 s'applique et le réalignement est sauté. Non reproduit sur le parc actuel (mesure du 30/09 : 94 publiés / 121 inclus, 10,7 s, succès) ; latent pour le Market. Parcours complet, `ready-for-UX-validation` avant `done` (`desktop/js/`, `core/ajax/` et `resources/daemon/transport/http_server.py` modifiés).

**Points fermés par cet epic :** CC-03 (Story 19.3), CC-18 (Story 19.4), CC-19 (Story 19.3), CC-29 (Story 19.5), CC-32 (Story 19.6, `done` le 2026-09-30), CC-22 (Story 19.1, correctif PR #172), CC-28 (Story 19.2, correctif 19-2b PR #178), CC-30 et CC-31 (Story 19.4, correctif 19-4b PR #181) et CC-14 P1 (19-0 AC1 + 19-3 AC7 + 19-4 AC7 ; P0 fait à l'étape 1 ; P2 hors périmètre). CC-04 est partiellement fermé : le volet contrat (décision canonique par commande, deux temporalités) est couvert par 19-0 AC1 / 19-3 AC6 ; le volet UI (jargon, gabarit, surface unique) relève de l'étape 4.

**CC-20 :** `scripts/deploy-to-box.sh` expose `local_secret` dans les arguments de `ssh`/`curl` (l.285, l.306) et les identifiants MQTT dans les arguments de `ssh`/`mosquitto_sub` (l.338-349). Une PR `fix/` dédiée est un préalable obligatoire à la preuve terrain de 19-1, suivie dans `sprint-status`.

**Dev notes :**
- source technique de cet epic : directive du mainteneur (session documentation 2026-09-27), reprenant l'analyse des 4 points d'appel divergents et des invariants I1-I7 + I11 ; aucune donnée de cette section n'est inventée au-delà de ce qui a été fourni.
- workflow BMAD complet (pas de fast-track) : chaque story passe par `create-story -> dev-story -> code-review`, et la Story 19.3 (UI) passe en plus par `ready-for-UX-validation` avant `done` (cf. `docs/bmad-parcours-rapide-complet.md`, précédent commit `2b2c49b`).
- `published_scope` / `resolve_published_scope` : ne jamais devenir un paramètre d'entrée de `evaluate_equipment()` — appliqué en aval par une fonction de filtre partagée unique (sync + "Publier"). Aujourd'hui, seul "Publier" applique un filtre (`_scope_entry_is_included`) ; le sync n'en applique aucun — la fonction partagée reste à établir par Story 19.4.

### Gates epic-level pe-epic-19

- une seule fonction pure `evaluate_equipment()` fait foi pour la décision de publication ; les 4 points d'appel (sync, navigation par pièce, aperçu, "Publier") la consomment tous à l'issue de l'epic.
- aucune régression du golden file / de l'inventaire MQTT retained tant que Story 19.1 (B1) n'a pas prouvé une parité stricte avant tout changement de comportement (Story 19.2).
- I11 est corrigé par découplage explicite (jamais par couplage forcé du secondaire sur le principal) — non-régression du pattern "metering plug" obligatoire.
- CC-03/CC-18/CC-19 et CC-14 P1 fermés et prouvés (parité, clic UI réel, cas de confiance/exclusion réels ou repli documenté) ; CC-04 est partiellement fermé et son volet UI reste à l'étape 4.
- aucun outil créé dans cet epic (Story 19.1) n'expose `local_secret`, en ligne de commande, en journal ou en sortie — vérifié comme critère d'acceptation testable.

### Epic 20 — Étape 4 : l'interface (surface unique pièce → équipement → commande)

**Statut :** `done` — clos le 2026-10-11 (6/6 stories `done`, gates epic-level tenus, rétrospective `pe-epic-20-retro-2026-10-11.md`). Ouvert le 2026-10-01. Cadrage documentaire (`sprint-change-proposal-2026-10-01-etape-4-interface.md`), à la suite directe de la clôture de pe-epic-19 (plan d'action d'Alexandre du 2026-09-26). Pas d'ouverture `PRODUCT_SCOPE`, aucun nouveau FR/NFR.

**Origine :** pe-epic-19 a fermé le volet contrat de CC-04 (décision canonique par commande, deux temporalités) mais a laissé son volet UI ouvert (jargon Jeedom, gabarit, surface unique), ainsi que CC-25 (équipements désactivés absents de la surface par pièce, état « non couverte » non rendu) et CC-26 (aucune interface pour poser un override de publication). La story 16.8, qui construit la navigation par pièce actuelle, est en `ready-for-UX-validation` depuis le 2026-10-02, après ses parcours navigateur réels du 2026-10-01 (`16-8-ac14-validation-2026-10-01.md`). Elle se termine sans nouveau code : AC5 amendé par décision d'Alex (2026-10-01, diagnostic chargé à l'ouverture de la pièce), AC9-AC10 corrigé par la PR #192, AC14 amendé par décision d'Alex (2026-10-02 : bascule prouvée par les tests unitaires, et au clic sur un aperçu simulé par le gate 20.0), puis validation UX. Décision d'Alex du 2026-09-29 08:13 : le clic réel sur la purge d'un override de publication est un critère obligatoire de cette étape.

**Valeur utilisateur :** une seule surface pièce → équipement → commande, sans jargon Jeedom, qui affiche fidèlement l'état réel de publication (y compris les équipements désactivés et les commandes non couvertes) et permet de poser ou retirer un override de publication directement depuis la navigation, sans passer par une synthèse ou une modale séparée.

**Résultat observable :** la surface unique consomme exclusivement `evaluate_equipment()` (contrat livré par pe-epic-19), rend l'arbre complet (équipements actifs et désactivés, commandes couvertes et non couvertes), permet l'exclusion/le forçage et leur purge par clic réel, et ne contient plus aucun gabarit Jeedom (« Mes templates », « Paramètre n°1 »…). La synthèse « Parc global » et la modale diagnostic distinctes sont retirées. Le rescan est accessible depuis la page principale. La documentation utilisateur décrit l'interface livrée.

**Prérequis :** gate de preuve UX outillé (Story 20.0) vert avant tout `done` d'interface de cet epic ; clôture de la story 16.8 avant le remplacement de sa navigation par la surface unique (une seule implémentation de navigation par pièce à la fois).

**Ordre de dépendance (obligatoire) :** `20.0` → `20.1` → (`20.2`, `20.4` en parallèle possible) → `20.3` → `20.5`. Aucune story d'interface (20.1 et suivantes) ne démarre avant que 20.0 soit `done`.

**Stories :**

- **Story 20.0 — Gate de preuve UX outillé.** Playwright sur la VM openclaw, compte Jeedom dédié (fourni par Alexandre), interception par défaut (aucune écriture n'est transmise à la box : toute écriture, override compris, reçoit une réponse simulée après vérification de sa charge utile ; lectures et aperçus restent réels, sauf simulation déclarée par le parcours ; `data/ha_overrides.json` et le témoin d'activité du démon sont relevés inchangés avant/après), vérifications minimales exécutées avant tout `done` d'interface de cet epic. Story bloquante, aucune valeur utilisateur directe.
- **Story 20.1 — Surface unique pièce → équipement → commande.** Fait de la navigation par pièce de 16.8 la surface unique d'édition (modèle Homebridge conservé, décision d'Alexandre du 2026-10-05), et reprend sans régression l'édition du type HA par commande de 16.8 (l'exclusion et le forçage viennent en 20.2). Diagnostic chargé à l'ouverture de la pièce ; pseudo-pièce « Sans pièce » en fin de liste ; commandes non couvertes visibles, grisées, jamais comptées bloquantes ; équipements désactivés inclus, dans un état neutre (ferme CC-25) ; pas de compteurs par pièce : le remplacement de la synthèse « Parc global » est porté par 20.3 (décision d'Alexandre du 2026-10-05). Dépend de 20.0 `done` et de 16.8 `done`.
- **Story 20.2 — Exclusion et forçage depuis la surface (CC-26).** Ajoute l'action de poser un override de publication (exclusion, forçage) depuis la surface unique, sur l'équipement et sur la commande ; sa purge (« revenir au mode automatique ») est prouvée par clic réel lors de la preuve terrain de la story (le gate 20.0 ne transmet aucune écriture), critère obligatoire posé par Alexandre le 2026-09-29. La story porte explicitement le sort des commandes `ambiguous_skipped` (17 cas réels connus au 2026-10-01, refusés au niveau 1 de la décision, avant `force_publish` : `decide_publication.py:94-96` et `:134`) : évolution de sémantique qui permet au forçage de les lever, ou forçage borné et dit comme tel ; choix d'Alexandre au cadrage de 20.2 : le forçage les lève, sous validation (décision du 2026-10-05) ; CC-26 n'est fermé que si ces cas réels sont traités par l'une de ces deux voies. Dépend de 20.1.
- **Story 20.3 — Suppression du gabarit Jeedom et libellés français d'usage (CC-04 volet UI).** Supprime la synthèse « Parc global » et la modale diagnostic, et décide puis livre ce qui remplace leurs compteurs dans la surface unique (décision d'Alexandre du 2026-10-05 ; faits à reprendre : la lecture de « Parc global » charge le diagnostic de tout le parc, et ses compteurs du contrat 4D comptent des équipements, sans les exclusions manuelles) ; remplace le jargon résiduel (« Mes templates », « Paramètre n°1 »…) par des libellés d'usage. Dépend de 20.1 et 20.2.
- **Story 20.4 — Rescan sur la page principale (CC-04 volet UI, fin).** Dépend de 20.1.
- **Story 20.5 — Documentation utilisateur réécrite (CC-07 d).** Décrit l'interface finale livrée par l'epic. Dépend de 20.1 à 20.4.

**Points fermés par cet epic (visés) :** CC-25, CC-26, CC-04 (volet UI, fermeture complète). CC-07 d (documentation utilisateur) fermé par Story 20.5.

**Dev notes :**
- source technique de cet epic : rétrospective `pe-epic-19-retro-2026-10-01.md` (résiduels CC-04 volet UI, CC-25, CC-26) + plan d'action d'Alexandre du 2026-09-26 + décision d'Alexandre du 2026-09-29 08:13 (clic réel obligatoire sur la purge d'override).
- la story 16.8 n'est pas reprise par cet epic : ses écarts (AC5 et AC14 amendés, AC9-AC10 corrigé par la PR #192, validation UX restante) restent portés par 16.8 elle-même ; 16.8 `done` est un prérequis de 20.1.
- workflow BMAD complet (pas de fast-track) : chaque story passe par `create-story -> dev-story -> code-review`, et toute story d'interface (20.1 et suivantes) passe en plus par `ready-for-UX-validation` avant `done`.
- décisions d'Alexandre du 2026-10-01 (16:22 et 17:58) consignées dans `sprint-change-proposal-2026-10-01-etape-4-interface.md` : synthèse et modale supprimées, exclusion et forçage sur l'équipement et la commande, pseudo-pièce « Sans pièce », commandes non couvertes visibles et grisées, diagnostic chargé à l'ouverture de la pièce, installation de Playwright, fichier d'identifiants sur la VM openclaw.
- le plugin exige un compte administrateur (`isConnect('admin')`) : le compte dédié n'isole rien, la protection repose sur l'interception de la story 20.0.

### Gates epic-level pe-epic-20

- la surface unique consomme exclusivement `evaluate_equipment()` ; aucun recalcul de décision propre à l'UI.
- CC-25 et CC-26 fermés et prouvés par clic réel, y compris la purge d'un override de publication.
- CC-04 (volet UI) fermé : aucun jargon Jeedom résiduel dans l'interface livrée.
- story 16.8 `done` avant la bascule effective sur la surface unique.
- gate 20.0 vert avant chaque `done` d'interface de cet epic ; aucune écriture transmise à Jeedom ni au démon pendant les parcours du gate ; les preuves terrain qui écrivent réellement suivent la règle de la revue Codex du 2026-10-01 (`sprint-change-proposal-2026-10-01-etape-4-interface.md`, « Risques et suivi »).
- documentation utilisateur réécrite et alignée sur l'interface livrée.

### Epic 21 — Solde des réserves de l'étape 4 (CC-44, CC-47)

**Statut :** `done` — clos le 2026-10-12 (story 21.1 `done`, réserve sur l'AC 13 a par décision d'Alexandre ; preuve : `21-1-preuve-terrain-2026-10-11.md` ; rétrospective : `pe-epic-21-retro-2026-10-12.md`). Ouvert le 2026-10-11 (create-story, session cloud déléguée, lecture seule). Numérotation et rattachement confirmés par Alexandre (décision Q0 A de la story 21.1, 2026-10-11 vers 20:35 : nouvel epic, l'epic 20 est clos et ne se rouvre pas). Cadrage documentaire à la demande directe du mainteneur, comme pe-epic-19 : pas de SCP dédié, aucune ouverture `PRODUCT_SCOPE`, aucun nouveau FR/NFR.

**Origine :** rétrospective `pe-epic-20-retro-2026-10-11.md` (risques résiduels) ; ordre décidé par Alexandre le 2026-10-11 à 15:48 : CC-44 + CC-47, puis CC-36 avec CC-51 et la story « compteurs », puis l'epic de parité HomeKit (CC-33).

**Valeur utilisateur :** Home Assistant reflète fidèlement Jeedom : un scénario désactivé ne laisse pas de bouton fantôme, et l'écran dit vrai sur une commande d'état déjà publiée par une entité secondaire (au lieu de l'annoncer « non publiée » et de la compter bloquante).

**Stories :**

- **Story 21.1 — Solde des réserves CC-44 (scénario désactivé) et CC-47 (affichage d'un état sans ordre On/Off déjà publié).** Fichier `21-1-solde-reserves-cc44-scenario-desactive-cc47-etat-sans-ordre-on-off.md`. `done` le 2026-10-12 (preuve terrain `21-1-preuve-terrain-2026-10-11.md`, déployé `30e6c80`, gate 20-0 réancré PASS). Historique : `ready-for-dev` (accordé par ClaudeBox au nom des décisions d'Alexandre du 2026-10-11 : Q0 A, Q1 A, Q2 A, Q2b C, Q3 C, Q4 A) : retrait des boutons de scénario désactivés, supprimés ou déjà fantômes (le broker fait foi) ; affichage et décompte d'une commande portée par un principal refusé et une entité publiée ; aucune publication ne change côté bloc B.

**Points visés :** CC-44 (réserve AC6 de 20-4), CC-47 (réserve de 20-2).

### Gates epic-level pe-epic-21

- un scénario désactivé n'a plus de bouton dans Home Assistant après le sync suivant (ou le traitement décidé en Q2), prouvé sur la box (inventaire avant/après, 0 erreur).
- la ligne, la synthèse et les totaux d'une commande portée par un principal refusé et par une entité secondaire publiée (5369 de l'équipement 579) disent qu'elle est publiée ; l'inventaire MQTT et le registre HA sont strictement identiques avant/après (aucune publication ne change).
- `PRODUCT_SCOPE` inchangé ; golden et contrat 4D verts.

### Epic 22 — Noms Jeedom dans Home Assistant et compteurs lisibles (CC-36, CC-51)

**État au 2026-11-13 (remise au propre BMAD) :** `in-progress`. 22.1 `done` (2026-10-12) ; 22.2 `done` (superseded par 25.1, 2026-10-18) ; 22.4 `done` (2026-11-01) ; **22.3 en `review`** : preuve terrain faite (2026-10-20), reste l'essai vocal du scénario 38 par Alexandre, qui conditionne la clôture de l'epic.

**Statut (cadrage) :** `in-progress` — cadrage documentaire du 2026-10-12 (session cloud déléguée, lecture seule) ; **décisions d'Alexandre du 2026-10-12 vers 05:50** (relayées par ClaudeBox) : 22.1 Q1 à Q6 A, **Q7 B** (`default_entity_id` = `<domaine>.<object_id actuel>` pour les entités nouvelles ou recréées) ; 22.2 Q1 A, Q2 A, Q3 A, Q4 B, Q5 A, Q6 C, Q7 A (sous réserve de la Task 0 a), Q8 A ; une story par sujet, **22.1 puis 22.2** ; les deux stories sont `ready-for-dev`. Aucune ouverture `PRODUCT_SCOPE`, aucun nouveau FR/NFR.

**Origine :** ordre décidé par Alexandre le 2026-10-11 à 15:48 (CC-44 + CC-47 faits en epic 21, puis CC-36 avec CC-51 et la story « compteurs », puis parité HomeKit CC-33) ; décision du 2026-10-01 à 18:21 : « le nom et la pièce Jeedom font foi partout » ; audit de parité du 2026-10-02 (44 noms sur 94 différents du nom Jeedom) ; mesure du 2026-10-12 (91 appareils, 29 à un autre nom que l'équipement Jeedom, 149 entités concernées ; relevé de terrain R1 de ClaudeBox) ; retour d'Alexandre du 2026-10-09 sur l'équipement 287 (CC-51).

**Valeur utilisateur :** Home Assistant et la voix (Assist) parlent le langage de Jeedom ; l'écran du plugin dit combien d'éléments sont réellement dans Home Assistant et ses boutons tiennent leur promesse.

**Objectif :** (1) un nom d'appareil unique par équipement, égal au nom Jeedom, la pièce Jeedom proposée à la création, un renommage Jeedom republié au sync suivant ; (2) des compteurs fondés sur la présence réelle dans HA (« publiés », « en attente d'application », « non pris en charge »), des libellés de portée clairs, la fin du libellé trompeur « Supprimer puis recréer » (CC-55), et deux limites de l'override de type (CC-58, CC-60).

**Périmètre :**
- noms d'appareil et d'entité dans la découverte MQTT, pièce suggérée, déclenchement de la republication, et `entity_id` des entités nouvelles ou recréées : HA 2026.9.4 n'applique plus `object_id` (41 entités d'avant le 2026-05-06 à `entity_id` technique, 306 depuis à `entity_id` dérivé des noms), donc `object_id`/`default_entity_id` fait partie de 22.1 (Q7) ;
- compteurs, actions d'équipement/entité, CC-55, CC-58, CC-60, reports P3 de 20-3, réécriture du bloc `compteurs` de `docs/fr_FR` (22.2).

**Hors périmètre :** parité HomeKit (CC-33, epic suivant) ; chantier Market ; tout changement d'`entity_id` ou d'`unique_id` des entités **existantes** ; captures d'écran de la documentation (après 22.2, par l'humain).

**Stories (`ready-for-dev`, décisions d'Alexandre du 2026-10-12) :**
- **Story 22.1 — Noms Home Assistant = noms Jeedom (CC-36).** Fichier `22-1-noms-home-assistant-egaux-noms-jeedom-cc36.md`. Démon seul. `ready-for-dev`.
- **Story 22.2 — Compteurs et lisibilité de la surface (compteurs, CC-51, CC-55, CC-58, CC-60, P3 de 20-3).** Fichier `22-2-compteurs-et-lisibilite-de-la-surface-cc51-cc55-cc58-cc60.md`. Démon + interface, `ready-for-UX-validation` avant `done`. `ready-for-dev`, après 22.1. Libellé « Supprimer de Home Assistant » (CC-55), compteurs publiés / en attente / non pris en charge. **`done` (superseded par 25.1** à sa preuve terrain du 2026-10-18 ; validation UX transférée à 25.5).
- **Story 22.3 — Nom d'entité identique au nom d'appareil.** Fichier `22-3-nom-d-entite-identique-au-nom-d-appareil.md`. Suite de 22.1 : `name: null` quand le nom d'entité égale celui de l'appareil. Démon seul. Déployée de fait le 2026-10-18 avec 25.1 ; preuve terrain en lecture seule le 2026-10-20 (`22-3-preuve-terrain-2026-10-20.md`). **`review`** : reste l'essai vocal du scénario 38 par Alexandre.
- **Story 22.4 — Pont jeedom2ha nommé dans Home Assistant.** Fichier `22-4-pont-jeedom2ha-nomme-dans-home-assistant.md`. Petite story corrective née de la relecture des médias de 23.2 : appareil pont `jeedom2ha_bridge` publié avec son binary_sensor de connectivité. **`done`** (contrôle visuel en production validé par Alexandre le 2026-11-01).

**Ordre retenu :** 22.1 puis 22.2 — 22.1 change ce qui est publié et décide si la recréation est le moyen d'appliquer noms et pièces, dont dépend le libellé de CC-55 ; 22.2 ne touche que l'écran. Découpage retenu : deux stories (QD).

**Points visés :** CC-36, CC-51, CC-55, CC-58, CC-60 (selon décisions) ; compteurs (décision du 2026-10-11 15:48).

**Dev notes :** workflow BMAD complet (`create-story -> dev-story -> code-review`) ; 22.2 passe en plus par `ready-for-UX-validation` ; sessions cloud déléguées sans accès box/HA ; aucun nom réel d'équipement, de pièce, de scénario ou de personne dans le dépôt (CC-48).

### Gates epic-level pe-epic-22

- gate 20-0 vert avant chaque `done` touchant l'interface ; aucune écriture transmise à la box par le gate.
- preuve terrain avec inventaire avant/après (registres appareils et entités de HA) : aucun `entity_id` ni `unique_id` d'entité existante ne change ; l'`entity_id` d'une entité nouvelle ou recréée suit la règle décidée en Q7 de 22.1 ; aucun nom ou pièce choisi à la main n'est écrasé ; les appareils qui changent de nom sont rapprochés de la liste des 29 mesurée le 2026-10-12.
- les compteurs affichés sont égaux au recomptage manuel d'une pièce réelle ; « publiés » vient de `published_in_ha`.
- `PRODUCT_SCOPE` inchangé ; golden et contrat 4D verts, sauf champs additifs justifiés.
- aucun nom réel dans le dépôt (CC-48).

### Epic 23 — Prêt pour le Market et la promotion

**Statut :** `done` — clos le 2026-11-01 : 23.1 à 23.5 `done`, 23.4 avec réserve (AC5 : mise à niveau et retour arrière documentés, non testés). Rétrospective : `pe-epic-23-retro-2026-11-13.md`.

**Statut (cadrage) :** `backlog` — créé le 2026-10-12 à la demande d'Alexandre, relayée par ClaudeBox. Les cinq stories sont `draft`: relecture ClaudeBox obligatoire avant tout `ready-for-dev`; ce cadrage n'autorise aucun développement.

**Valeur :** un plugin démontrable, installable et honnêtement documenté avant promotion et bêta Market, sans donnée de la maison.

**Faits à revalider au démarrage :** main `070da70` ne streame que sensor/binary_sensor/switch; lumières optimistes et volets sans position; `LICENSE` GPL-2.0 contre AGPL dans info/README; `beta` est ancienne et l'installation GitHub n'est pas documentée.

**Ordre :** A1/A2/A3 et 22.1/22.2 restent inchangés et prioritaires (22.1 puis 22.2). 23.1 attend le snapshot vierge VM 122; 23.3 peut être préparée en parallèle mais sa preuve utilise 23.1. 23.2 dépend de 23.1 et 22.2 `done`, après les compteurs. 23.4 attend le snapshot vierge et la branche maintenue décidée par A2/C1. 23.5 commence par une décision d'Alexandre et bloque seulement la soumission Market payante.

**Garde-fous :** CC-48; VM et snapshots par clawbox (unité A66), Chrome par ClaudeBox; aucune donnée ou accès maison dans Git; une story = une PR; après approbation, workflow `create-story → dev-story → code-review`.

- **23.1** démo synthétique Jeedom/Mosquitto/HA rejouable et snapshot `demo`.
- **23.2** captures et vidéo Playwright rejouables depuis 23.1.
- **23.3** streaming `LIGHT_STATE`/luminosité et `FLAP_STATE`/position, avec parité et limites.
- **23.4** installation GitHub testée sur VM vierge, alignée sur la branche réellement maintenue.
- **23.5** fiche licence, puis alignement après décision écrite d'Alexandre.

### Epic 24 — Parité HomeKit : ce qui est piloté par la voix dans Apple Maison l'est par Assist dans HA (CC-33)

**Statut :** `done` — **clos le 2026-11-13** (remise au propre BMAD, décisions d'Alexandre de 22:46) : 24.1, 24.2, 24.4 à 24.7, 24.9 et 24.11 à 24.17 `done` ; **24.8 `done` avec réserve** (preuve D3 reportée au déshivernage, circuit hiverné) ; 24.3 abandonnée sans livraison (2026-10-21) ; **24.10 reportée hors epic** (`backlog`, à recadrer dans le prochain epic de revue fonctionnelle/UX). Rétrospective optionnelle. Côté epic 18 : 18.2 et 18.4 marquées superseded par 24.9 et 24.8, 18.1 neutralisée par 24.6.

**Statut (cadrage) :** `in-progress` — cadrage documentaire du 2026-10-12 (session cloud déléguée, sans accès box, Home Assistant ni secret), à la demande d'Alexandre (ordre du 2026-10-11 à 15:48 : après les epics 21 et 22, la parité HomeKit ; l'epic 23 est pris par le chantier Market). Proposition : `sprint-change-proposal-2026-10-12-parite-homekit.md`, **statut `decided`**. **Décisions d'Alexandre du 2026-10-12 à 13:22** (relayées par ClaudeBox) : Q1 **modifiée** (la sémantique « exclu par plugin » est conservée : pas de raison `voie_native`, options A, B, C écartées), Q2 B, Q3 A, Q4 A, Q5 A, Q6 A, Q7 A, Q8 A, Q9 A (version ajustée par la R1), Q10 A ; Q11 (exposer à Assist les 5 boutons de scénario, geste côté HA) : oui, fait par ClaudeBox à 13:30. **24.1 et 24.2 sont `ready-for-dev`** (accordé par ClaudeBox au nom de ces décisions) ; **24.3 à 24.10 restent `draft`** jusqu'à leur `create-story`, après la baseline. Aucune ouverture `PRODUCT_SCOPE` n'est décidée par ce cadrage.

**Origine :** décision d'Alexandre du 2026-10-01 (amendée le même jour) ; mesure du 2026-10-10 par le référentiel de ClaudeBox (118 équipements exposés à HomeKit plus 5 accessoires de scénario ; 110 dans HA par une voie ou l'autre, soit 93 % ; 99 exposés à Assist, soit 84 % ; 68 par jeedom2ha ; écarts : 5 scénarios, 15 équipements à type manquant ou remplacé, 2 sous-accessoires sans eqLogic, le reste côté HA).

**Valeur utilisateur :** la maison n'est configurée qu'une fois, dans Jeedom. Ce qui se pilote ou se consulte par la voix dans Apple Maison se pilote ou se consulte par Assist dans HA, par une seule voie par équipement : l'intégration native de HA quand elle existe (le plugin s'efface et le dit), jeedom2ha pour tout le reste.

**Objectif :** (1) savoir, par un signal lu dans Jeedom, quels équipements sont exposés à HomeKit, sans jamais modifier la configuration Homebridge, les types génériques ni l'exposition Assist ; (2) rendre la décision mesurable par un export JSON versionné, sans SSH ; (3) ne pas publier les plugins que HA intègre nativement : ils restent « exclus par plugin » (décision Q1 du 12/10 ; pas de raison `voie_native`), avec leurs `logicalId` dans l'export, le mode « plugins en test » étant à justifier (24.3) ; (4) projeter par défaut tout équipement exposé à HomeKit, la pièce n'écartant plus ; (5) combler les types manquants (scénarios, ventilateur, portail et garage, vanne, serrure, résiduels).

**Périmètre :**
- champs additifs `homekit_exposed`, `homekit_exposed_source`, `logicalId` (équipement et commande) de `getFullTopology()` à `evaluate_equipment()` ;
- fichier `data/jeedom2ha_decision_export.json` (`schema_version: 1`), route du démon, relais PHP d'administrateur ; `jeedom2ha_cache.json` conservé tel quel ;
- (retiré par la décision Q1 du 12/10 : plus de raison `voie_native`, donc aucune modification des artefacts figés `models/taxonomy.py`, `models/cause_mapping.py`, `models/ui_contract_4d.py` ni des tables de libellés) ;
- projection par défaut des équipements exposés ; ouvertures gouvernées de `valve` et `lock` (FR40/NFR10), de `fan` seulement si un ventilateur à vitesse apparaît et changement de type d'un `cover` pour le portail et le garage ; éventuellement `scene` (Q8).

**Hors périmètre :** toute écriture dans la configuration Homebridge, les types génériques Jeedom ou l'exposition à Assist ; un indicateur Assist dans le plugin ; les sous-accessoires sans eqLogic et l'alignement côté HA (référentiel de ClaudeBox) ; `media_player`, `siren`, `event`, `vacuum` ; la remontée d'état des lumières et des volets (story 23.3) ; le chantier Market.

**Recoupements :**
- **23.3** (remontée d'état des lumières et volets) : propriétaire du mécanisme de streaming et des lignes `light` et `cover` de `sync/state.py` ; les stories 24 n'y touchent pas et n'ajoutent qu'une entrée par nouveau domaine, après sa fusion ; 24.7 en dépend pour l'état d'un `cover` ; l'export reflète le streaming sans le construire (voir la section 7.1 de la proposition).
- **Epic 18** (backlog) : 24.8 et 24.9 recouvrent 18.4 (`valve`) et 18.2 (`lock`) ; 24.6 n'ouvre plus `fan` (R1) ; recommandation (Q9) : l'epic 24 absorbe 18.2 et 18.4, l'epic 18 garde 18.0, 18.1, 18.3, 18.5.
- **22.2** : mêmes fichiers (`http_server.py`, `desktop/js`, compteurs) : 24.2 et suivantes attendent 22.2 `done`.

**Stories (cadrage du 2026-10-12, toutes `draft` à l'origine ; état final entre crochets) :**

- **Story 24.1 — Signal d'exposition HomeKit et identifiants physiques.** `homekit_exposed` (+ provenance) et `logicalId` d'équipement et de commande, de bout en bout, additifs, sans changement de comportement. Task 0 faite par ClaudeBox le 12/10 (règle d'exposition de Homebridge : pièce + équipement + valeur par défaut ; scénarios inclus) ; deux cas à confirmer. Fichier `24-1-signal-d-exposition-homekit-et-identifiants-physiques.md`. Taille S à M. **`ready-for-dev`** (2026-10-12, accordé par ClaudeBox au nom des décisions d'Alexandre). [`done` 2026-10-12]
- **Story 24.2 — Export JSON versionné du contrat de décision.** Fichier `data/jeedom2ha_decision_export.json`, `schema_version: 1`, par équipement, par commande et par scénario ; route du démon et relais PHP d'administrateur ; écriture atomique ; aucun nom, aucun secret. Dépend de 24.1. Fichier `24-2-export-json-versionne-du-contrat-de-decision.md`. Taille L. Une capture « avant » (baseline) par ClaudeBox suit son déploiement. **`ready-for-dev`** (2026-10-12, Q5 A et Q6 A). [`done` 2026-10-20, validation UX d'Alexandre]
- **Story 24.3 — Mode « plugins en test » (à justifier).** Décision Q1 du 2026-10-12 : « exclu par plugin » conservé, **plus de raison `voie_native`**, aucune modification des artefacts figés ; ne reste que le mode « plugins en test » (Q2 B), à justifier au `create-story` (retirer un plugin de `excludedPlugins` suffit déjà à le tester), **sinon la story est abandonnée**. `draft`. **create-story du 2026-10-20 : recommandation d'abandon** (aucune garantie démontrable par rapport au retrait de `excludedPlugins` ; 3 équipements candidats réels sur les 119 exposés de la baseline, 38 autres étant des plugins natifs écartés par décision du 01/10) ; décision finale à Alexandre / ClaudeBox, statut non changé. Fichier `24-3-voie-native-plugins-natifs-non-publies-et-mode-test.md` (nom conservé pour la traçabilité). Taille S si maintenue. [**abandonnée** sans livraison, décision ClaudeBox du 2026-10-21 ; notée `done` faute de statut dédié]
- **Story 24.4 — Projection par défaut des équipements exposés à HomeKit.** La pièce n'écarte plus ; seules l'exclusion explicite de l'équipement et une impossibilité technique écartent ; une raison canonique pour chaque commande (Q3, Q4). Change la production. **create-story du 2026-10-20** : intègre la correction « exposition effective » (`homekit_exposed` ET `enabled`) à l'export (champ additif `homekit_exposed_effective`, `schema_version` inchangé) et à la projection ; effet chiffré sur la baseline : +3 équipements publiés attendus (5 au plus), 0 pour les autres causes ; `draft`, `ready-for-dev` non accordé. Dépend de 24.1 (et de 24.3 seulement si elle est maintenue). Fichier `24-4-projection-par-defaut-des-equipements-exposes-a-homekit.md`. Taille M à L. [`done` 2026-11-01]
- **Story 24.5 — Scénarios exposés à HomeKit.** R1 (ClaudeBox, 12/10) : cause établie (boutons présents dans HA, non exposés à Assist, outil de parité aveugle aux boutons de scénario) ; la story se réduit aux scénarios dans l'export et à la documentation (Q8 A). Dépend de 24.2. Fichier `24-5-scenarios-exposes-a-homekit.md`. Taille S, documentaire. [`done` 2026-11-01]
- **Story 24.6 — Ventilateurs (et aspirateurs) : équivalents fonctionnels.** R1 (ClaudeBox, 12/10) : 8 équipements `FAN_*` (5 aspirateurs), aucun à vitesse ; avec Q7 A ils restent `switch` et sont classés « équivalents fonctionnels » dans l'export ; `fan` (18.1) ne s'ouvre que si un ventilateur à vitesse apparaît. Fichier `24-6-ventilateurs-et-aspirateurs-fan.md`. Taille S, documentaire. [`done` 2026-11-01]
- **Story 24.7 — Portail et garage : `cover`.** `GB_*`, `BARRIER_STATE`, `GARAGE_STATE` ; dépend de 23.3 pour l'état (l'option `cover` optimiste, Q10 C, est écartée). Fichier `24-7-portail-et-garage-cover.md`. Taille M à L. [`done` 2026-11-13]
- **Story 24.8 — Vanne d'arrosage : `valve`.** Ouverture gouvernée. Recoupe 18.4. Fichier `24-8-vanne-d-arrosage-valve.md`. Taille M. [`done` **avec réserve** 2026-11-13 : preuve D3 (ouverture/fermeture réelles sur le virtuel, autres vannes en lecture seule) reportée au déshivernage ; 18.4 superseded]
- **Story 24.9 — Serrure : `lock`.** Ouverture gouvernée, risque de sécurité documenté. Recoupe 18.2. Fichier `24-9-serrure-lock.md`. Taille M. [`done` 2026-11-12 ; 18.2 superseded]
- **Story 24.10 — Écarts résiduels après mesure.** Prise `ENERGY_ON/OFF` et capteur sans température ni humidité ; portée à fixer sur la baseline. Fichier `24-10-ecarts-residuels-apres-mesure.md`. Taille S à M. [**reportée hors epic** le 2026-11-13, `backlog`, jamais cadrée : à recadrer dans le prochain epic de revue fonctionnelle/UX]

**Stories ajoutées en cours d'epic (2026-11-01 à 2026-11-13), toutes `done` :**

- **Story 24.11 — Gate 20-0 : cible choisie à l'exécution** pour le parcours `exclusion-publication-non-publiee` (décision d'Alexandre du 2026-11-01, option b). Fichier `24-11-gate-cible-dynamique-exclusion-publication.md`. [`done` 2026-11-01]
- **Story 24.12 — Boutons d'équipement routés vers Jeedom**, familles sensibles refusées. Fichier `24-12-boutons-equipement-routes-vers-jeedom.md`. [`done` 2026-11-12]
- **Story 24.13 — Journaliser le motif d'échec d'un ordre renvoyé par Jeedom** (`error_detail`, `reason_code` inchangé). Fichier `24-13-journaliser-le-motif-d-echec-d-un-ordre-renvoye-par-jeedom.md`. [`done` 2026-11-12]
- **Story 24.14 — Décision de publication stable entre deux synchros** (scénarios, raison des équipements). Fichier `24-14-decision-de-publication-stable-entre-deux-synchros.md`. [`done` 2026-11-13]
- **Story 24.15 — Thermostat : `climate` complet** (état, consigne, mode). Fichier `24-15-thermostat-climate-complet.md`. [`done` 2026-11-13]
- **Story 24.16 — Verrou de thermostat confirmé par l'état réel.** Fichier `24-16-verrou-thermostat-confirmation-etat-reel.md`. [`done` 2026-11-13]
- **Story 24.17 — Interrupteurs secondaires confirmés par l'état réel.** Fichier `24-17-switch-secondaires-confirmation-etat-reel.md`. [`done` 2026-11-13]
- **Story 24.18 — Synchro légère quand seule l'activation d'un scénario publié change** (epic rouvert le 2026-11-23). Fichier `24-18-synchro-legere-activation-scenario.md`. [`review` : PR #422 fusionnée et déployée le 2026-11-23, preuve terrain à consigner]
- **Story 24.19 — Barrière en mode bascule : transmettre l'ordre comme Homebridge** (go d'Alexandre du 2026-12-21 à 23:57). OPEN / CLOSE transmis depuis « arrêté » ou un état inconnu, refus seulement vers la position atteinte ou en cours d'atteinte, aucun retoggle. Fichier `24-19-barriere-toggle-parite-homebridge.md`. [`ready-for-dev` 2026-12-22]

**Ordre retenu (proposé) :** `24.1` → `24.2` → baseline (ClaudeBox) → `24.4` (24.3, si elle est maintenue, passe avant) → `24.5` → types un par un `24.6` → `24.7` → `24.8` → `24.9` → `24.10`. L'export précède tout changement de comportement pour que le gate de chaque story ait un « avant ».

**Points visés :** CC-33 ; ne ferme aucun autre point ouvert.

**Dev notes :** workflow BMAD complet (`create-story -> dev-story -> code-review`) ; toute story qui touche l'écran passe en plus par `ready-for-UX-validation` et le gate 20-0 ; preuve terrain par ClaudeBox (inventaire des registres avant/après, comparaison d'exports) ; une session cloud n'a ni box ni HA ; aucun nom réel d'équipement, de pièce, de scénario ou de personne dans le dépôt (CC-48) ; une story = une PR.

### Journal des décisions

- 2026-10-12 — Cadrage documentaire (cette PR) : stories `draft`, questions Q1 à Q10.
- 2026-10-12, midi — R1 (ClaudeBox) : vérifications en lecture seule intégrées.
- 2026-10-12, 13:22 — **Décisions d'Alexandre** (relayées par ClaudeBox) : Q1 « exclu par plugin » conservé, Q2 B, Q3 A, Q4 A, Q5 A, Q6 A, Q7 A, Q8 A, Q9 A (ajustée R1), Q10 A, Q11 oui.
- 2026-10-12, 13:30 — ClaudeBox expose à Assist les 5 boutons de scénario.
- 2026-10-12 — R2 : `pe-epic-24` `in-progress` ; 24.1 et 24.2 `ready-for-dev`.
- 2026-10-20 — create-story 24.3 et 24.4 (session cloud déléguée, documentaire) : 24.3 recommandée à l'abandon (décision à Alexandre / ClaudeBox) ; 24.4 enrichie de l'exposition effective et du chiffrage de la baseline ; les deux restent `draft`.
- 2026-10-21 — 24.3 abandonnée (ClaudeBox, règle d'Alexandre du 12/10 : maintenue seulement si justifiée).
- 2026-11-01 à 2026-11-13 — stories 24.11 à 24.17 ajoutées et closes (gate, correctifs et compléments de parité nés des preuves terrain).
- 2026-11-13, 22:46 — **Décisions d'Alexandre** : 24.8 `done` avec réserve (D3 au déshivernage) ; 24.10 reportée hors epic ; epic `done` ; côté epic 18, 18.2 et 18.4 superseded, 18.1 neutralisée par 24.6.
- 2026-11-23 — epic rouvert pour 24.18 (correctif, décision d'Alexandre).
- 2026-12-22 — 24.19 ajoutée (correctif du portail en mode bascule, go d'Alexandre du 21/12 à 23:57, décisions D1 à D4 validées par ClaudeBox).

### Gates epic-level pe-epic-24

- l'export `schema_version: 1` est lisible sans SSH ; une capture « avant » et une capture « après » encadrent chaque story qui change la production (conservées hors dépôt) ;
- tout équipement exposé à HomeKit a une décision et une raison canonique ; chaque commande d'un tel équipement a une ligne avec sa raison dans l'export ;
- les plugins natifs restent « exclus par plugin » (`excluded_plugin`, `exclu_par_plugin`), sans changement de libellé ni de contrat figé ; l'export porte leurs `logicalId` ; le mode « plugins en test », **s'il est maintenu (abandon recommandé le 2026-10-20)**, est vide par défaut et marqué dans l'export ;
- un équipement **effectivement** exposé à HomeKit (`homekit_exposed` ET `enabled`) n'est jamais écarté par sa pièce ; seules l'exclusion explicite de l'équipement et une impossibilité technique l'écartent ;
- le plugin n'écrit ni la configuration Homebridge, ni un type générique Jeedom, ni une exposition Assist ;
- pour chaque type ouvert : entrée `HA_COMPONENT_REGISTRY`, mapper, cas nominal et d'échec de `validate_projection()`, contrat 4D non régressé, `SWITCH_*`/`ENERGY_*` non régressés, inventaire avant/après et liste des références à l'ancien `entity_id` ;
- gate 20-0 vert avant chaque `done` qui touche l'écran ; golden et contrat 4D verts (champs additifs justifiés) ; aucun nom réel dans le dépôt (CC-48).

### Epic 25 — Refonte de la surface de configuration (A+B+C)

**Statut :** `done` — clos le 2026-10-21 : 9/9 stories `done` (validation UX d'Alexandre le 2026-10-20 à 22:46 ; Jeedom 4.5 minimum, décision du 2026-10-21 08:36). 25.5 n'a pas de fichier de story (traçabilité dans `sprint-status.yaml`, PR #324 et #330). Rétrospective : `pe-epic-25-retro-2026-11-13.md`.

**Statut (cadrage) :** `backlog` — cadrage documentaire du 2026-10-18 (ClaudeBox, relais des décisions d'Alexandre), issu du refus de validation UX de 22-2 le 2026-10-18 à 17:58 (« pas clair, brouillon, pas très joli ») et d'un diagnostic UX/UI indépendant (`diagnostic-ux.md`, 15 problèmes) avec maquettes de trois directions (`maquettes.html`). Les cinq stories sont `backlog` : relecture ClaudeBox obligatoire sur chaque story avant tout `ready-for-dev` ; ce cadrage n'autorise aucun développement ni fusion. Cadrage complet : `_bmad-output/planning-artifacts/ux/2026-10-18-refonte-surface/CADRAGE.md`.

**Origine :** 22-2 déployée et prouvée le 2026-10-12, restée `ready-for-UX-validation` ; refus UX d'Alexandre le 2026-10-18 17:58 ; diagnostic UX/UI indépendant (captures réelles du 18/10, code de la surface) et maquettes à données fictives (CC-48) ; **décision d'Alexandre du 2026-10-18 18:15 : les trois directions A + B + C**, après validation de faisabilité Jeedom par ClaudeBox.

**Valeur utilisateur :** une surface de configuration par pièce cohérente (une seule grammaire visuelle, un seul vocabulaire), lisible en vue d'ensemble (page principale) et exploitable pour un travail fin (vue maître-détail), sur les deux thèmes Jeedom, sans régression de performance.

**Objectif :** (1) une fonction d'état unique (plan + réalité → état) qui remplace les trois sources de vérité contradictoires actuelles ; (2) le glossaire unique imposé partout (équipement : Publié / À appliquer / Bloqué / Exclu / Désactivé / Rien à publier ; commande : Publiée / Bloquée / Ignorée / Exclue ; réglage : Automatique / Toujours / Jamais), sans « override » ni franglais résiduel ; (3) la palette sémantique sur les variables de thème Jeedom (clair/sombre), sans couleur en dur ; (4) une vue d'ensemble actionnable sur la page principale (barre de santé, jauge maison filtrante, cartes de pièce) ; (5) une vue maître-détail pleine hauteur qui remplace la modale (arbre pièces → équipements, détail à droite), repliable sous un seuil de largeur ; (6) une route agrégée côté démon qui sert B et C sans explosion du nombre de requêtes à l'ouverture.

**Périmètre :** `desktop/js` et `desktop/php` de la surface de configuration par pièce (fenêtre de pièce, page principale, nouvelle vue maître-détail) ; une route agrégée côté démon (lecture seule, dérivée de la fonction d'état, pas de nouveau champ de décision) ; variables CSS `--j2ha-*` sous les deux thèmes ; libellés i18n et leurs tests Node ; `index.md`/`compteurs.md` réécrits pour le nouveau vocabulaire.

**Hors périmètre :** le contrat de décision (`evaluate_equipment()`, `CommandDecision`), les artefacts figés (`models/taxonomy.py`, `models/cause_mapping.py`, `models/ui_contract_4d.py`) et les tables de mapping ; toute donnée ou capture de la maison réelle (CC-48 ; démo VM 122 et box pour la preuve terrain, identifiants seuls) ; les epics 23 (Market) et 24 (parité HomeKit), sauf dépendance de planning sur 22-2.

**Décisions de cadrage (ClaudeBox, 2026-10-18 18:22, dans le cadre validé par Alexandre) :**
- **Q1 (clôture de 22-2) :** 22-2 passe à `done` (superseded par 25.1) au moment de la preuve terrain de 25.1 ; sa validation UX est transférée à 25.5.
- **Q2 (fraîcheur des jauges B) :** premier incrément sans temps réel poussé — jauges calculées à l'ouverture de la page, après chaque action, à chaque fin de synchro, plus un bouton « Actualiser ».
- **Q3 (seuil de repli du panneau C) :** à mesurer pendant 25.4, valeur par défaut 1024 px ; la preuve inclut l'iPad mural en mode desktop.
- **Q4 (retrait de l'ancienne modale) :** inclus dans 25.4, pas de story séparée.

**Contraintes à tenir (détail : `CADRAGE.md`, section « Contraintes Jeedom », vérifiées sur la box Jeedom 4.6.1 le 2026-10-18) :** thème via `<body data-theme>` et variables du core (`--bg-color`, `--al-success-color`, etc.) ; jQuery 3.6 / Bootstrap 3 / bootbox / jeeDialog / jeedomUtils / Font Awesome 5 local uniquement, aucune bibliothèque externe ; CSS préfixé `.j2ha-…` ; tester clair/sombre + bascule auto et Jeedom 4.4 ; libellés via `{{…}}`/`__()` avec tests Node de libellés alignés (modèle 20-3, 22-2) ; route agrégée obligatoire pour éviter les requêtes multiples à l'ouverture.

**Stories (`backlog`, relecture ClaudeBox obligatoire avant tout `ready-for-dev`) :**
- **Story 25.1 — Socle A : état unique, glossaire, palette de thème.** Fonction d'état unique, glossaire imposé, palette `--j2ha-*` sur les deux thèmes, réorganisation de la fenêtre de pièce sans changer la structure grille + modale. Doc et tests de libellés réalignés. Clôt 22-2 (`done`, superseded) à la preuve terrain.
- **Story 25.2 — Route agrégée côté démon.** États par pièce et par équipement en un appel, cache, invalidation à la synchro. Prérequis de performance pour 25.3 et 25.4.
- **Story 25.3 — Page principale B.** Barre de santé, jauge maison filtrante (ouverture, après action, fin de synchro, bouton Actualiser — Q2), cartes de pièce segmentées ; icône/couleur Jeedom des objets et regroupement des cartes par objet parent (Q8 de 25.1, tranché le 2026-10-18 : exclu de 25.1, traité ici). Dépend de 25.1 et 25.2.
- **Story 25.4 — Vue maître-détail C.** Remplace la modale (retrait inclus — Q4) par une vue pleine hauteur : arbre pièces → équipements, détail à droite, panneau repliable sous un seuil mesuré pendant la story (défaut 1024 px — Q3), preuve incluant l'iPad mural en mode desktop. Dépend de 25.1 à 25.3.
- **Story 25.6 — Vue C filtrée sur la pièce d'entrée (D2).** Depuis une carte, l'arbre de la vue C n'affiche que cette pièce ; bouton « Toutes les pièces » pour élargir ; portée portée par le fragment d'URL (`#j2ha-vue=…`, entrées d'historique à état `null`, #302) ; zéro requête supplémentaire ; gate 20-0 adapté sans affaiblissement (registre d'assertions de 25.4). Dépend de 25.4. Story : `25-6-vue-c-filtree-sur-la-piece.md`.
- **Story 25.7 — Cause d'exclusion affichée.** « par le plugin X », « par la pièce », « individuelle » (« Jamais ») sur la ligne de l'arbre, dans le détail et sur la carte ; donnée existante (`equipment_decision.publication_reason` de la route 25.2) ; glossaire de 25.1, pas de 7ᵉ état, « Désactivé » prime ; interface seule, ni démon ni liste blanche modifiés. Dépend de 25.6. Story : `25-7-cause-exclusion-affichee.md`.
- **Story 25.8 — Exclusion de pièce depuis la surface (D1, D3).** Mécanisme A1 `excludedObjects` seul ; route ajax PHP dédiée qui ne lit, modifie et écrit que cette clé, puis relecture (`scanTopology`) explicite ; contrôles sur la carte B (sans ouvrir la pièce) et dans le détail de pièce C ; confirmation chiffrée « N entités seront retirées de Home Assistant » ; effet immédiat, aucune purge implicite ; `excluded` dans `j2haRoomsTree`, carte « Pièce exclue » ; « Sans pièce » non excluable ; route déclarée comme écriture simulée dans `policy.mjs` ; idempotence ; inventaire HA avant / après par ClaudeBox ; une pièce exclue prime sur « Toujours » (D1, sans changement du démon). Dépend de 25.7. Story : `25-8-exclusion-piece-depuis-la-surface.md`.
- **Story 25.9 — Page de configuration : plugins seuls (D4).** Retrait du champ « Pièces exclues » (renvoi vers la surface) ; « Plugins exclus » en liste à cocher des plugins présents, même clé `excludedPlugins`, même format ; `saveFilteringConfig` n'écrit plus `excludedObjects` (sans l'effacer) ; `index.md` mis à jour. Dépend de 25.8. Story : `25-9-configuration-plugins-seuls.md`.
- **Story 25.5 — Recette UX finale et preuve terrain.** Validation UX finale d'Alexandre sur A+B+C (reprend la validation UX transférée de 22-2 — Q1) ; captures pour 23-2 sur la démo VM 122 ; preuve terrain CC-48. Clôture l'epic.

**Ordre retenu :** 25.1 → 25.2 → 25.3 → 25.4 → 25.6 → 25.7 → 25.8 → 25.9 → 25.5 (extension du 2026-10-19 : `sprint-change-proposal-2026-10-19-revue-ux-25.md`, statut decided, décisions D1 à D4 d'Alexandre ; 25.5 est élargie aux stories 25.6 à 25.9). Les stories 25.6 à 25.9 sont `backlog` (create-story du 2026-10-19) : relecture ClaudeBox obligatoire avant tout `ready-for-dev`.

**Points visés :** clôture UX de 22-2 (CC-36/CC-51 restent acquis côté démon, seule la surface change) ; aucune ouverture `PRODUCT_SCOPE`.

**Dev notes :** workflow BMAD complet (`create-story -> dev-story -> code-review`) ; chaque story qui touche l'écran passe par `ready-for-UX-validation` et le gate 20-0 avant `done` ; sessions cloud déléguées sans accès box/HA ; aucun nom réel d'équipement, de pièce, de scénario ou de personne dans le dépôt (CC-48) ; une story = une PR.

### Gates epic-level pe-epic-25

- une seule fonction d'état (plan + réalité → état) pilote la fenêtre de pièce, la page principale et la vue maître-détail ; aucune des trois vérités contradictoires actuelles ne subsiste.
- le glossaire du `CADRAGE.md` est respecté à l'écran et dans les tests de libellés ; aucun « override » ni terme franglais résiduel.
- aucune couleur en dur : toutes les teintes d'état viennent des variables `--j2ha-*`, correctes en clair et en sombre (bascule auto comprise) et sur Jeedom 4.4 et 4.6.1. *(Amendé le 2026-10-21, décision d'Alexandre : le plugin exige Jeedom 4.5 ; la preuve sur Jeedom 4.4 sort du périmètre et l'epic est clos sur la box Jeedom 4.6.1.)*
- B et C sont servis par la route agrégée de 25.2 ; pas de régression du nombre de requêtes à l'ouverture de la page.
- gate 20-0 vert avant chaque `done` qui touche l'écran ; validation UX d'Alexandre avant le `done` de 25.5 ; aucun nom réel dans le dépôt (CC-48).

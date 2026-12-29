# Changelog — jeedom2ha

>**NOTE**
>
>S'il n'y a pas d'information sur la mise à jour, c'est que celle-ci concerne uniquement de la documentation, une traduction ou des corrections mineures.

---

# À la publication — v1.3.0 — Première version distribuée par la source GitHub

- Première version distribuée par la source GitHub de Jeedom. Il faut Debian 12 et Jeedom 4.5 au minimum
- Interface refaite : l'état de la maison se lit d'un coup d'œil, une liste « À faire » montre ce qui demande une action, et un arbre avec recherche donne accès à chaque pièce et à chaque équipement
- Vous voyez pourquoi un équipement n'est pas publié, et vous pouvez exclure une pièce entière depuis la page du plugin
- Scénarios au choix, dans un onglet dédié : ceux qui étaient déjà publiés le restent, un nouveau scénario n'est publié que si vous le demandez. Un scénario désactivé garde son bouton dans Home Assistant, en grisé
- Portails et portes motorisées : ils apparaissent comme des ouvrants, avec leur état réel, et non plus comme de simples boutons. Un capteur « État » indique aussi l'arrêt en cours de route
- Volets : Home Assistant ne propose plus que les boutons « Ouvrir », « Fermer » et « Arrêter » qui ont une commande dans Jeedom. Les brise-soleil orientables s'ouvrent et se ferment avec leurs propres boutons
- Serrures et vannes d'arrosage : elles apparaissent comme de vraies serrures et de vraies vannes, avec leur état réel
- Thermostats : la température mesurée s'affiche dans Home Assistant ; la consigne, le mode et le verrouillage s'y règlent
- Alarmes : l'état réel est affiché, et l'armement « présent », « absent » ou « nuit » lance le mode d'alarme que vous avez associé dans le plugin Homebridge. Un code de désarmement est possible ; Home Assistant l'envoie en clair au broker MQTT, qu'il faut donc protéger
- Les modes Jeedom (par exemple « auto » ou « manu ») sont publiés en liste de choix. Un équipement qui a plusieurs ordres On et Off utilise maintenant ceux qui sont reliés à son état
- En option, décochée par défaut : un appareil « Santé de Jeedom » indique l'état des démons, le nombre de mises à jour disponibles, le nombre de messages et la version de Jeedom
- Connexion au broker : si le démon est arrêté, le bouton de la configuration le démarre lui-même. Jeedom impose 45 secondes entre deux démarrages : un compte à rebours l'indique, et « Démon redémarré » n'est coché que si c'est vrai
- Après une mise à jour depuis la 1.2.0, vérifiez vos automatisations : les entités des portails, portes motorisées, serrures et vannes peuvent avoir changé d'identifiant dans Home Assistant. Les noms affichés suivent désormais ceux de Jeedom, sauf ceux que vous avez choisis vous-même

# 2026-10-11 — v1.2.0 — Nouvelle interface par pièce et documentation réécrite

- Nouvelle page principale : un bandeau de santé (Bridge, MQTT, Dernière synchro, Dernière opération), la zone « Actions Home Assistant » et une carte par pièce (plus une carte « Sans pièce »)
- Configuration par pièce : la fenêtre d'une pièce liste ses équipements, dit pour chacun s'il sera publié dans Home Assistant et, sinon, pourquoi, avec les mots de l'écran
- Tableau des commandes à quatre colonnes (« Commande », « Type Jeedom », « Override HA », « Diagnostic ») : le type Home Assistant d'une commande se choisit directement, avec vérification instantanée
- Nouveaux boutons « Exclure », « Forcer » (avec aperçu avant écriture) et « Revenir au mode automatique », par équipement et par entité Home Assistant ; « Appliquer » pour publier un réglage en attente ; chaque bouton grisé explique pourquoi dans une infobulle
- « Republier » et « Supprimer puis recréer » disponibles pour le parc, une pièce ou un équipement, avec confirmation et mise en garde
- « Rescanner la topologie Jeedom » directement sur la page principale
- Compteurs en haut de la fenêtre d'une pièce
- Retrait de l'ancienne synthèse globale du parc, du bouton « Diagnostic » et de l'onglet de la fiche d'équipement : leur contenu vit désormais dans la configuration par pièce
- Documentation utilisateur réécrite pour décrire cet écran, avec la liste des causes de non-publication

# 2026-09-27 — v0.3.0

- Le plugin est désormais prévu pour Debian 11 et 12
- La version du plugin est lisible (0.3.0), et le démon l'indique dans son journal à son démarrage

# Mars 2026 — premières versions

- Lecture de vos équipements Jeedom avec leurs pièces, et publication dans Home Assistant des lumières (simples et variables), des volets et des prises
- Configuration de la connexion au broker MQTT (détection automatique de MQTT Manager ou saisie manuelle, chiffrement TLS) et affichage de l'état de la connexion
- Remontée en continu des états Jeedom vers Home Assistant, et pilotage depuis Home Assistant avec confirmation de l'état réel
- Disponibilité du pont et des équipements indiquée dans Home Assistant
- Exclusions par plugin, par pièce et par équipement, et choix de la politique de publication (équipements sûrs, ou sûrs et probables)
- Commandes en double de même type générique : gérées sans doublon
- Premier écran de diagnostic de couverture avec suggestions de correction (remplacé depuis par la configuration par pièce)
- Nouvelle icône du plugin et documentation réécrite

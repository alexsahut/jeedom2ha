# Contribuer à Jeedom2HA

[English version below](#contributing-to-jeedom2ha)

## Comment ce plugin est développé

Autant le dire franchement : Jeedom2HA est développé avec l'aide d'agents d'IA, sous la direction de son auteur. Les changements passent par des tests automatiques et une relecture, et l'auteur utilise le plugin chez lui au quotidien. Cela n'exclut pas les erreurs : vos retours sont utiles.

## Signaler un problème

Ouvrez un [ticket](https://github.com/alexsahut/jeedom2ha/issues/new/choose) avec le formulaire adapté : « Problème » ou « Équipement manquant ou mal reconnu ». Un ticket est public : retirez-en les codes, jetons, adresses et noms.

Pour une faille de sécurité, n'ouvrez pas de ticket : suivez [SECURITY.md](SECURITY.md).

## Proposer une correction

1. Pour un changement important, ouvrez d'abord un ticket pour en discuter.
2. Créez une branche courte depuis `main`, par exemple `fix/mon-sujet` ou `docs/mon-sujet`.
3. Limitez-vous à un seul sujet, avec un test quand le comportement change.
4. Lancez `scripts/ci-local.sh`, qui reproduit localement les vérifications du projet.
5. Ouvrez une pull request vers `main`, jamais vers `beta` ni `stable`, avec un titre au format [Conventional Commits](https://www.conventionalcommits.org/fr/), par exemple `fix(sync): corriger l'état d'un volet`.

Une contribution préparée avec une IA est acceptée : dites-le dans la pull request, et relisez et testez ce que vous proposez.

## Licence

Le projet est sous licence [AGPL-3.0-or-later](LICENSE). En proposant une contribution, vous acceptez qu'elle soit publiée sous cette licence.

---

# Contributing to Jeedom2HA

## How this plugin is developed

To be upfront: Jeedom2HA is developed with the help of AI agents, under the direction of its author. Changes go through automated tests and a review, and the author uses the plugin at home every day. Mistakes can still happen, so your feedback is useful.

## Reporting a problem

Open an [issue](https://github.com/alexsahut/jeedom2ha/issues/new/choose) with the matching form: "Problème" (problem) or "Équipement manquant ou mal reconnu" (missing or misidentified device). The forms are in French, but you can answer in English. Issues are public: remove any codes, tokens, addresses and names.

For a security vulnerability, do not open an issue: follow [SECURITY.md](SECURITY.md).

## Proposing a fix

1. For a significant change, open an issue first to discuss it.
2. Create a short-lived branch from `main`, for example `fix/my-topic` or `docs/my-topic`.
3. Stick to a single topic, with a test when behaviour changes.
4. Run `scripts/ci-local.sh`, which reproduces the project's checks locally.
5. Open a pull request against `main`, never `beta` or `stable`, with a [Conventional Commits](https://www.conventionalcommits.org/en/) title, for example `fix(sync): correct a cover state`.

Contributions prepared with AI are welcome: say so in the pull request, and review and test what you submit.

## License

The project is licensed under [AGPL-3.0-or-later](LICENSE). By submitting a contribution, you agree to its publication under this license.

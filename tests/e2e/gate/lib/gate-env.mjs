// tests/e2e/gate/lib/gate-env.mjs
/**
 * Réglages du gate propres à l'installation, lus dans l'environnement seulement : le dépôt est public et ne porte que des
 * valeurs neutres. Une variable absente arrête l'outil AVANT tout contact ; aucune valeur neutre n'est jamais employée.
 */

/** Valeur d'une variable obligatoire, ou erreur claire. */
export function requireGateEnv(name, env = process.env) {
  const value = env[name];
  if (typeof value !== 'string' || value === '') throw new Error(`variable-absente: ${name}`);
  return value;
}

/** Origine autorisée : exactement la variable, une origine https nue (ni chemin, ni barre finale, ni joker), sinon refus. */
export function requireGateOrigin(env = process.env) {
  const value = requireGateEnv('JEEDOM2HA_GATE_ORIGIN', env);
  let url;
  try {
    url = new URL(value);
  } catch {
    throw new Error('variable-invalide: JEEDOM2HA_GATE_ORIGIN');
  }
  if (url.protocol !== 'https:' || url.origin !== value || value.includes('*')) {
    throw new Error('variable-invalide: JEEDOM2HA_GATE_ORIGIN');
  }
  return value;
}

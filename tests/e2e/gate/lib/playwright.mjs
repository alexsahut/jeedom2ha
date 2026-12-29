// tests/e2e/gate/lib/playwright.mjs
/** Résolution de Playwright hors dépôt, commune aux outils du gate. */

import { createRequire } from 'node:module';
import path from 'node:path';
import { requireGateEnv } from './gate-env.mjs';

const GATE_TOOLS_DIR = process.env.JEEDOM2HA_GATE_TOOLS || '/home/dev/.openclaw/tools/jeedom2ha-gate';

export function loadPlaywright() {
  requireGateEnv('JEEDOM2HA_GATE_TOOLS');
  const toolsPackageJson = path.join(GATE_TOOLS_DIR, 'package.json');
  const requireFromTools = createRequire(toolsPackageJson);
  try {
    return requireFromTools('playwright');
  } catch (err) {
    throw new Error(
      `Playwright introuvable depuis ${GATE_TOOLS_DIR} (résolu via ${toolsPackageJson}) : ${err.message}`
    );
  }
}

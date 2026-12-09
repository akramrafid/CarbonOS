import fs from 'node:fs';
import path from 'node:path';

/**
 * Generates src/components/ui/solarIcons.generated.js from the official
 * @iconify-json/solar npm package (480 Design Solar Bold Duotone set).
 * Zero hand-authored SVG paths; zero runtime external CDN fetches.
 */
const SOLAR_ICON_NAMES = [
  'add-circle-bold-duotone',
  'add-folder-bold-duotone',
  'alt-arrow-down-bold-duotone',
  'alt-arrow-left-bold-duotone',
  'alt-arrow-right-bold-duotone',
  'arrow-left-bold-duotone',
  'arrow-right-bold-duotone',
  'arrow-right-up-bold-duotone',
  'arrow-up-bold-duotone',
  'bag-4-bold-duotone',
  'bell-bing-bold-duotone',
  'bill-check-bold-duotone',
  'bill-list-bold-duotone',
  'book-2-bold-duotone',
  'buildings-2-bold-duotone',
  'bus-bold-duotone',
  'calculator-bold-duotone',
  'camera-bold-duotone',
  'card-2-bold-duotone',
  'cart-large-2-bold-duotone',
  'chart-2-bold-duotone',
  'chart-square-bold-duotone',
  'check-circle-bold-duotone',
  'checklist-minimalistic-bold-duotone',
  'clipboard-check-bold-duotone',
  'clipboard-list-bold-duotone',
  'clock-circle-bold-duotone',
  'close-circle-bold-duotone',
  'close-square-bold-duotone',
  'code-2-bold-duotone',
  'command-bold-duotone',
  'copy-bold-duotone',
  'cpu-bolt-bold-duotone',
  'danger-triangle-bold-duotone',
  'database-bold-duotone',
  'delivery-bold-duotone',
  'document-add-bold-duotone',
  'document-bold-duotone',
  'document-text-bold-duotone',
  'download-minimalistic-bold-duotone',
  'earth-bold-duotone',
  'export-bold-duotone',
  'eye-bold-duotone',
  'factory-bold-duotone',
  'file-check-bold-duotone',
  'file-code-bold-duotone',
  'file-text-bold-duotone',
  'filter-bold-duotone',
  'fingerprint-bold-duotone',
  'globe-bold-duotone',
  'graph-bold-duotone',
  'graph-new-up-bold-duotone',
  'hamburger-menu-bold-duotone',
  'history-bold-duotone',
  'home-2-bold-duotone',
  'inbox-archive-bold-duotone',
  'inbox-line-bold-duotone',
  'info-circle-bold-duotone',
  'layers-bold-duotone',
  'leaf-bold-duotone',
  'letter-bold-duotone',
  'link-bold-duotone',
  'list-check-bold-duotone',
  'lock-keyhole-bold-duotone',
  'login-3-bold-duotone',
  'logout-3-bold-duotone',
  'magnifer-bold-duotone',
  'map-bold-duotone',
  'map-point-bold-duotone',
  'map-point-wave-bold-duotone',
  'minus-circle-bold-duotone',
  'monitor-bold-duotone',
  'moon-stars-bold-duotone',
  'notebook-bold-duotone',
  'pen-new-square-bold-duotone',
  'planet-bold-duotone',
  'pulse-2-bold-duotone',
  'question-circle-bold-duotone',
  'refresh-bold-duotone',
  'refresh-circle-bold-duotone',
  'satellite-bold-duotone',
  'server-path-bold-duotone',
  'settings-bold-duotone',
  'shield-bold-duotone',
  'shield-check-bold-duotone',
  'shield-warning-bold-duotone',
  'sort-vertical-bold-duotone',
  'square-academic-cap-bold-duotone',
  'square-arrow-right-up-bold-duotone',
  'stars-bold-duotone',
  'stars-minimalistic-bold-duotone',
  'sun-2-bold-duotone',
  't-shirt-bold-duotone',
  'table-bold-duotone',
  'tag-bold-duotone',
  'tree-bold-duotone',
  'truck-bold-duotone',
  'tuning-2-bold-duotone',
  'upload-minimalistic-bold-duotone',
  'user-circle-bold-duotone',
  'users-group-rounded-bold-duotone',
  'verified-check-bold-duotone',
  'wallet-money-bold-duotone',
  'water-sun-bold-duotone',
  'widget-bold-duotone',
];

const root = process.cwd();
const srcPath = path.join(root, 'node_modules', '@iconify-json', 'solar', 'icons.json');
const outPath = path.join(root, 'src', 'components', 'ui', 'solarIcons.generated.js');

const raw = JSON.parse(fs.readFileSync(srcPath, 'utf8'));
const defaultWidth = raw.width || 24;
const defaultHeight = raw.height || 24;

const extracted = {};
for (const name of SOLAR_ICON_NAMES) {
  const def = raw.icons[name];
  if (!def) {
    throw new Error(`Missing Solar icon in @iconify-json/solar: ${name}`);
  }
  extracted[name] = {
    body: def.body,
    width: def.width || defaultWidth,
    height: def.height || defaultHeight,
  };
}

const banner = `/* eslint-disable */\n// Auto-generated verbatim from @iconify-json/solar (480 Design Solar Bold Duotone).\n// Run: node scripts/sync_solar_icons.mjs\n\n`;
const output = `${banner}export const SOLAR_ICONS = ${JSON.stringify(extracted)};\n`;
fs.writeFileSync(outPath, output, 'utf8');
console.log(`Generated ${Object.keys(extracted).length} Solar Bold Duotone icons -> ${path.relative(root, outPath)} (${(Buffer.byteLength(output) / 1024).toFixed(1)} KB)`);

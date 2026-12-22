// What CarbonOS can and cannot do. inference/capabilities.json is the only source; both back ends read the same file.
import MODEL from '../../inference/capabilities.json' with { type: 'json' };

export const CAPABILITY_STATUSES = MODEL.statuses;
export const CAPABILITIES = MODEL.capabilities;

const suffix = (language) => (String(language).startsWith('bn') ? 'bn' : 'en');

/** One capability with its text in the reader's language. */
export function getCapability(id, language = 'en') {
  const c = CAPABILITIES.find((item) => item.id === id);
  if (!c) throw new Error(`Unknown capability ${id}`);
  const l = suffix(language);
  const status = CAPABILITY_STATUSES[c.status];
  return { id: c.id, status: c.status, statusLabel: status[l], statusMeaning: status[`meaning_${l}`], name: c[`name_${l}`], note: c[`note_${l}`] };
}

/**
 * Runs inside the page itself, while the code of the workspace is still downloading: asks the service for what every
 * section needs first, the session and the reference data. esgAuth.js and esgApi.js take each answer once; where there
 * is none they ask themselves. It decides nothing and shows nothing. Self-contained, because the page carries its text.
 */
export function workspaceStart(api) {
  const page = /** @type {any} */ (window);
  if (page.__workspaceStart || page.__ESG_E2E_TOKEN__) return;
  const start = page.__workspaceStart = /** @type {any} */ ({ answers: {} });
  try {
    if (sessionStorage.getItem('carbonos.esg.demo_signed_out') === 'true') return;
    const saved = JSON.parse(sessionStorage.getItem('carbonos.esg.demo_session') || 'null');
    let open;
    if (saved && saved.access_token) {
      if (saved.expires_at && Date.now() / 1000 > saved.expires_at) return; // the workspace renews it
      open = Promise.resolve(saved);
    } else {
      start.session = fetch(`${api}/api/esg/demo/session`, { method: 'POST' });
      open = start.session.then((res) => (res.ok ? res.clone().json() : null));
    }
    start.ready = open.then((session) => {
      if (!session) return;
      const persona = (session.personas || {})[session.active_persona || 'owner'];
      const token = (persona && persona.token) || session.access_token;
      const organization = (persona && persona.organization_id) || session.tenant_id; // the fictional supplier has its own
      const ask = (path) => {
        const answer = fetch(api + path, { headers: { Authorization: `Bearer ${token}`, 'X-Organization-Id': organization } });
        answer.catch(() => {}); // the workspace asks again and reports it
        start.answers[token + organization + path] = answer;
        return answer;
      };
      ['/api/esg/me', '/api/esg/organizations', '/api/esg/activity-types', '/api/esg/facilities?limit=200'].forEach(ask);
      const periods = ask('/api/esg/periods?limit=200');
      if (/[?&]section=(?!overview)/.test(location.search)) return;
      // The Command Center opens with the latest calculation of up to eight periods.
      periods.then((res) => res.clone().json()).then((list) => {
        if (list.items.length <= 8) list.items.forEach((p) => ask(`/api/esg/periods/${p.id}/calculations/latest`));
      }).catch(() => {});
    }).catch(() => {});
  } catch { /* storage is blocked: the workspace starts by itself */ }
}

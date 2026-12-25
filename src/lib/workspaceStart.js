/**
 * Runs inside the page itself, while the code of the workspace is still downloading: asks the service for what every
 * section needs first, the session and the reference data, and for the Command Center, Industrial Monitoring and Carbon Projects their first
 * figures. esgAuth.js and esgApi.js take each answer once; where there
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
      const address = new URLSearchParams(location.search);
      if (address.get('section') === 'monitoring') {
        // The meters, then what the open view shows first for the last seven days. The rules are those of MonitoringPanel
        // (tests/js/workspaceStart.test.mjs compares the two); a wrong guess costs one request and shows nothing wrong.
        const meters = '/api/esg/meters';
        ask(`${meters}/overview`).then((res) => res.clone().json()).then((o) => {
          const f = o.facilities.find((x) => x.id === address.get('facility')) || o.facilities.find((x) => o.points.some((p) => p.facility_id === x.id)) || o.facilities[0];
          const points = o.points.filter((p) => p.facility_id === f?.id);
          const view = address.get('view') || 'site';
          if (!points.length || (address.get('from') && view !== 'incidents')) return;
          const end = new Intl.DateTimeFormat('sv-SE', { timeZone: f.time_zone }).format(new Date(o.now));
          const start = new Date(Date.parse(`${end}T00:00:00Z`) - 6 * 86_400_000).toISOString().slice(0, 10);
          const report = (p) => p.nature !== 'STATE' && ask(`${meters}/points/${p.id}/report?start=${start}&end=${end}&step=hour`);
          if (view === 'meter') {
            const roots = points.filter((p) => !points.some((x) => x.id === p.parent_id));
            const p = points.find((x) => x.id === address.get('meter')) || roots.find((x) => points.some((y) => y.parent_id === x.id)) || roots[0];
            report(p);
            ask(`${meters}/points/${p.id}`);
          }
          if (view === 'site' && points.length <= 12) points.forEach(report);
          if (view === 'site' || view === 'compare') ask(`${meters}/balance?facility_id=${f.id}&start=${start}&end=${end}`);
          if (view === 'compare') ask(`${meters}/bills?facility_id=${f.id}`);
          if (view === 'incidents') ask(`${meters}/incidents?facility_id=${f.id}&limit=100&only_open=true`);
        }).catch(() => {});
      }
      if (address.get('section') === 'carbon-projects') {
        const project = address.get('project');
        if (project) ask(`/api/esg/carbon/projects/${encodeURIComponent(project)}`);
        else if ((address.get('view') || 'projects') === 'projects') ask('/api/esg/carbon/projects?limit=50');
      }
      if (/[?&]section=(?!overview)/.test(location.search)) return;
      // The Command Center opens with the latest calculation of up to eight periods.
      periods.then((res) => res.clone().json()).then((list) => {
        if (list.items.length <= 8) list.items.forEach((p) => ask(`/api/esg/periods/${p.id}/calculations/latest`));
      }).catch(() => {});
    }).catch(() => {});
  } catch { /* storage is blocked: the workspace starts by itself */ }
}

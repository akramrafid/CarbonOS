import test from 'node:test';
import assert from 'node:assert/strict';
import { readdirSync, readFileSync } from 'node:fs';
import nextConfig from '../../next.config.mjs';
import { PAGE_TITLES } from '../../src/content/pageTitles.js';

const pages = readdirSync('src/app', { recursive: true }).map(String).filter((f) => f.endsWith('page.jsx'));
const address = (file) => `/${file.replace(/\([a-z]+\)\/?/, '').replace(/\/?page\.jsx$/, '')}`;

test('every page names itself in the browser tab, in both languages', () => {
  for (const [path, titles] of Object.entries(PAGE_TITLES)) {
    assert.equal(titles.length, 2, path);
    assert.match(titles[1], /[\u0980-\u09ff]/, `${path} has no Bangla title`);
  }
  for (const file of pages.filter((f) => !f.includes('callback') && !f.startsWith('dev/') && address(f) !== '/')) {
    const source = readFileSync(`src/app/${file}`, 'utf8');
    const named = source.match(/generateMetadata = pageMetadata\('([^']+)'/)?.[1];
    if (address(file) === '/platform/esg') assert.match(source, /generateMetadata = workspaceMetadata/);
    else assert.ok(named === address(file) || (named === 'retired' && address(file).includes('[')), `${file} names itself ${named}`);
  }
});

test('there are at most 32 pages, and an address that was a second name of a page still leads to it', async () => {
  assert.ok(pages.length <= 32, `${pages.length} pages`);
  const known = new Set(pages.map(address));
  for (const { source, destination } of await nextConfig.redirects()) {
    assert.ok(!known.has(source), `${source} is a page and a redirect`);
    assert.ok(known.has(destination) || [...known].some((p) => p.endsWith('/[slug]') && destination.startsWith(p.replace('[slug]', ''))), `${source} leads to ${destination}, which is no page`);
  }
});

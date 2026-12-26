// Run with node --test tests/export-range.test.cjs
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

test('export follows the selected window even during an unfinished refresh', () => {
  const directory = path.join(__dirname, '../app/static');
  const html = fs.readFileSync(path.join(directory, 'index.html'), 'utf8');
  const options = [...html.match(/<select[^>]+id="window"[^>]*>(.*?)<\/select>/s)[1]
    .matchAll(/<option value="(\d+)"( selected)?>([^<]+)</g)];
  assert.equal(options.length, 4);
  const link = {};
  let change;
  const range = {addEventListener(event, handler) { if (event === 'change') change = handler; }};
  function select([, value, , textContent]) {
    range.value = value;
    range.selectedOptions = [{textContent}];
  }
  select(options.find(option => option[2]));
  assert.ok(html.includes('id="export-history" href="/api/export.csv?minutes=' + range.value + '"'));
  const elements = {window: range, 'export-history': link, refresh: {addEventListener() {}}};
  vm.runInNewContext(fs.readFileSync(path.join(directory, 'app.js'), 'utf8'), {
    document: {getElementById: id => elements[id]}, window: {addEventListener() {}},
    fetch: () => new Promise(() => {}), setInterval() {}
  });
  assert.equal(link.href, '/api/export.csv?minutes=120');
  for (const option of options) {
    select(option);
    change();
    assert.equal(link.href, '/api/export.csv?minutes=' + option[1]);
    assert.ok(link.textContent.includes(option[3].toLowerCase()));
  }
});

test('a slow refresh skips stale history and fetches only the last selection', async () => {
  const requests = [];
  const rendered = [];
  let release, change;
  const range = {value: '120', selectedOptions: [{textContent: 'Last 2 hours'}],
    addEventListener(event, handler) { change = handler; }};
  const elements = {window: range, 'export-history': {}, refresh: {addEventListener() {}}};
  const context = vm.createContext({
    document: {getElementById: id => elements[id]}, window: {addEventListener() {}},
    setInterval() {}, rendered,
    async fetch(url) {
      if (url.includes('/history')) {
        requests.push(url);
        if (requests.length === 1) await new Promise(resolve => { release = resolve; });
      }
      return {ok: true, json: async () => ({points: [url]})};
    }
  });
  vm.runInContext(fs.readFileSync(path.join(__dirname, '../app/static/app.js'), 'utf8'), context);
  vm.runInContext(`
    renderOverview = renderProcesses = renderSecurity = () => {};
    drawChart = () => rendered.push(points[0]);
  `, context);
  for (const minutes of ['1440', '30']) {
    range.value = minutes;
    change();
  }
  release();
  await new Promise(resolve => setImmediate(resolve));
  assert.deepEqual(requests, ['/api/history?minutes=120', '/api/history?minutes=30']);
  assert.deepEqual(rendered, ['/api/history?minutes=30']);
});

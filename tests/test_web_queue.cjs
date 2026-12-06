// Run from repository root: node tests/test_web_queue.cjs
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const {execFileSync} = require('node:child_process');
const context = {window: {}};
vm.runInNewContext(fs.readFileSync('index.html', 'utf8').split('<script id="core">')[1].split('</script>')[0], context);
const csv = `review_id,product_id,rating,date,status,replied
missing,p,1,,approved,no
future,p,2,2026-11-19,approved,no
tie-first,p,1,2026-11-17T03:00:00+03:00,approved,no
old,p,2,2026-11-01,approved,no
tie-second,p,1,2026-11-17T00:00:00Z,approved,no
invalid-date,p,1,invalid,approved,no
replied,p,1,2026-11-17,approved,yes
pending,p,1,2026-11-17,pending,no
invalid-rating,p,six,2026-11-17,approved,no
positive,p,5,2026-11-17,approved,no
no-product,,1,2026-11-18,approved,no
`;
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'woo-queue-'));
try {
  const file = path.join(dir, 'reviews.csv');
  fs.writeFileSync(file, csv);
  for (const replyDays of [0, 1, 7, 30]) {
    const web = context.window.runTool(csv, {asOf: '2026-11-18', replyDays});
    const cli = execFileSync('python3', ['woo_review_doctor.py', file, '--as-of', '2026-11-18', '--reply-days', String(replyDays)], {encoding: 'utf8'});
    assert.equal(web, cli);
    const rows = web.split('Reply queue (oldest first):\n')[1].trim().split('\n').slice(1);
    assert.deepEqual(rows.map(row => row.split(' | ')[0]), ['old', 'tie-first', 'tie-second', 'no-product', 'future', 'missing', 'invalid-date']);
    assert.equal(rows[3], 'no-product | (no product) | 1 | 0.0');
  }
} finally { fs.rmSync(dir, {recursive: true, force: true}); }
console.log('Reply queue order and CLI/web parity passed for 4 reply windows.');

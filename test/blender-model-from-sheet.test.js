import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, mkdtempSync, readFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const scripts = fileURLToPath(new URL('../collection/skills/blender-model-from-sheet/scripts/', import.meta.url));
const fixture = name => fileURLToPath(new URL(`./fixtures/blender-model-from-sheet-${name}.py`, import.meta.url));
const images = spawnSync('python3', ['-c', 'import PIL, numpy'], { encoding: 'utf8' }).status === 0;
const noImages = images ? false : 'python3 with Pillow and numpy is not available';
const blender = process.env.BLENDER || 'blender';
const available = spawnSync(blender, ['--version'], { encoding: 'utf8' }).status === 0;
const noBlender = available || process.env.BLENDER ? false : `Blender unavailable (${blender}); set BLENDER or add blender to PATH`;

function run(command, args) {
  const result = spawnSync(command, args, {
    encoding: 'utf8', timeout: 60000, maxBuffer: 4 * 1024 * 1024, env: { ...process.env, PYTHONDONTWRITEBYTECODE: '1' },
  });
  assert.ifError(result.error);
  return { status: result.status, output: result.stdout + result.stderr, stdout: result.stdout };
}
const py = (script, ...args) => run('python3', [join(scripts, script), ...args]);
const json = path => JSON.parse(readFileSync(path, 'utf8'));

function workspace(t) {
  const dir = mkdtempSync(join(tmpdir(), 'amk-sheet-'));
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  const made = run('python3', [fixture('images'), dir]);
  assert.equal(made.status, 0, made.output);
  return dir;
}

test('compare.py enforces 95 % outline overlap per view', { skip: noImages }, async t => {
  const dir = workspace(t);
  const compare = (renders, spec = 'spec.json', ...args) => {
    const result = py('compare.py', join(dir, spec), join(dir, renders), ...args);
    const report = join(dir, renders, 'compare.json');
    return { ...result, report: existsSync(report) ? json(report) : null };
  };

  await t.test('a matching model passes', () => {
    const result = compare('good');
    assert.equal(result.status, 0, result.output);
    assert.equal(result.report.accepted, true);
    assert.equal(result.report.min_iou, 0.95);
    for (const view of ['front', 'right', 'back']) {
      assert.equal(result.report.views[view].status, 'pass');
      assert.ok(result.report.views[view].iou > 0.95 && result.report.views[view].iou < 1);
    }
    assert.match(result.stdout, /OUTLINE ACCEPTED/);
    assert.ok(existsSync(join(dir, 'good', 'compare.png')));
  });

  await t.test('one bad view fails the whole model and names the view and the height', () => {
    const result = compare('no-arm');
    assert.equal(result.status, 1, result.output);
    assert.equal(result.report.accepted, false);
    assert.equal(result.report.views.front.status, 'fail');
    assert.equal(result.report.views.back.status, 'pass');
    const [low, high] = result.report.views.front.worst_band.z_m;
    assert.ok(low > 1 && high < 1.35, `${low}..${high}`);
    assert.match(result.stdout, /FAIL\s+front.*below 0\.95/);
    assert.match(result.stdout, /NOT ACCEPTED/);
  });

  await t.test('a lower working limit is never acceptance', () => {
    const result = compare('no-head', 'spec.json', '--min-iou', '0.7', '--previous', join(dir, 'good', 'compare.json'));
    assert.equal(result.status, 0, result.output);
    assert.equal(result.report.accepted, false);
    assert.match(result.stdout, /acceptance needs 0\.95/);
    assert.match(result.stdout, /-0\.\d+ since the previous version/);
    assert.equal(compare('good', 'spec.json', '--min-iou', '0').status, 2);
  });

  await t.test('a model beside the centre line fails with the cause', () => {
    const result = compare('off-centre');
    assert.equal(result.status, 1, result.output);
    assert.match(result.report.views.front.hint, /moved -9 px sideways the overlap is 1\.000: check center_px/);
  });

  await t.test('a cut-off or missing render cannot pass', () => {
    const cut = compare('cut-off', 'spec.json', '--min-iou', '0.5');
    assert.equal(cut.status, 1, cut.output);
    assert.match(cut.report.views.front.why, /cut off at the right/);
    const missing = compare('missing');
    assert.equal(missing.status, 1);
    assert.match(missing.stdout, /no render back\.png/);
    assert.equal(missing.report.accepted, false);
  });

  await t.test('a limit of the sheet needs a number and a reason, and is reported, not passed', () => {
    const refused = compare('good', 'no-reason.json');
    assert.notEqual(refused.status, 0);
    assert.match(refused.output, /sheet_limit needs/);
    const reached = compare('no-arm', 'limited.json');
    assert.equal(reached.status, 3, reached.output);
    assert.equal(reached.report.accepted, false);
    assert.equal(reached.report.views.front.status, 'limited');
    assert.match(reached.stdout, /LIMITED front.*one arm is drawn in another pose/);
    assert.match(reached.stdout, /not a pass/);
    const below = compare('no-head', 'limited.json');
    assert.equal(below.status, 1, below.output);
    assert.match(below.stdout, /below its sheet limit 0\.9/);
    assert.equal(compare('good', 'limited.json').status, 0, 'a view that reaches 0.95 needs no exception');
  });
});

test('measure_ref.py finds out whether a sheet allows 95 %', { skip: noImages }, async t => {
  const dir = workspace(t);
  await t.test('a clean sheet is drafted and checked', () => {
    const draft = py('measure_ref.py', join(dir, 'sheet.png'), '--height-m', '1.8', '--out', join(dir, 'draft.json'));
    assert.equal(draft.status, 0, draft.output);
    const spec = json(join(dir, 'draft.json'));
    assert.deepEqual(Object.keys(spec.views), ['front', 'right', 'back']);
    assert.equal(spec.ground_px, 500);
    assert.equal(spec.meters_per_px, 0.004);
    const check = py('measure_ref.py', '--check', join(dir, 'spec.json'));
    assert.match(check.stdout, /^CLEAN: 95%/m);
  });
  await t.test('views that disagree give the highest number a model can reach', () => {
    const check = py('measure_ref.py', '--check', join(dir, 'bent.json'));
    assert.match(check.stdout, /NOT CLEAN/);
    const [, overlap, ceiling] = /overlap (0\.\d+), so no model exceeds (0\.\d+)/.exec(check.stdout);
    assert.ok(Math.abs((1 + Number(overlap)) / 2 - Number(ceiling)) < 0.002);
    assert.ok(Number(ceiling) < 0.95);
  });
  await t.test('separate transparent images become one spec', () => {
    const draft = py('measure_ref.py', `front=${join(dir, 'front.png')}`, `right=${join(dir, 'right.png')}`,
      '--height-m', '1.8', '--out', join(dir, 'separate.json'));
    assert.equal(draft.status, 0, draft.output);
    const spec = json(join(dir, 'separate.json'));
    assert.equal(spec.views.right.reference, 'right.png');
    assert.equal(spec.views.front.meters_per_px, 0.004);
    assert.match(py('measure_ref.py', '--check', join(dir, 'separate.json')).stdout, /^CLEAN/m);
  });
  await t.test('a line drawing is measured as a filled figure with its real gap', () => {
    assert.match(py('measure_ref.py', '--check', join(dir, 'line.json')).stdout, /enclosed gaps are/);
    const profile = py('measure_ref.py', '--spec', join(dir, 'line-filled.json'), '--profile', 'front', '--step', '200');
    const row = profile.stdout.split('\n').find(line => /^\s+250 /.test(line));
    assert.match(row, /-0\.400 -0\.1\d+ \| \+0\.1\d+ \+0\.40\d/);
  });
});

test('trace.py records joints and inner lines before modelling', { skip: noImages }, async t => {
  const dir = workspace(t);
  await t.test('landmarks become 3D joints, lines become metres', () => {
    const result = py('trace.py', join(dir, 'spec.json'), join(dir, 'study'));
    assert.equal(result.status, 0, result.output);
    const trace = json(join(dir, 'study', 'trace.json'));
    assert.deepEqual(trace.landmarks_3d['shoulder.L'],
      { x: 0.3, y: 0, z: 1.18, views: ['front', 'right'], z_spread_mm: 0 });
    assert.deepEqual(trace.views.front.lines.neck, { axes: ['x', 'z'], points: [[-0.16, 1.4], [0.16, 1.4]] });
    assert.deepEqual(trace.views.front.palette.map(([colour]) => colour), ['#963c28', '#78321e']);
    for (const view of ['front', 'right', 'back']) assert.ok(existsSync(join(dir, 'study', `trace-${view}.png`)));
  });
  await t.test('a view without landmarks or without a look at its inner lines fails', () => {
    const result = py('trace.py', join(dir, 'untraced.json'), join(dir, 'untraced'));
    assert.equal(result.status, 1, result.output);
    assert.match(result.stdout, /MISSING right: no landmarks/);
    assert.match(result.stdout, /MISSING back: no inner lines/);
  });
  await t.test('views that place a joint at different heights are reported', () => {
    const result = py('trace.py', join(dir, 'disagree.json'), join(dir, 'disagree'));
    assert.match(result.stdout, /VIEWS DISAGREE shoulder\.L: height differs by 80 mm/);
  });
  await t.test('the recorded lines can be drawn on sheet and render', () => {
    const out = join(dir, 'neck.png');
    const pair = py('zoom.py', join(dir, 'spec.json'), join(dir, 'good'), 'front', '240,120,360,180', '--trace', '--out', out);
    assert.equal(pair.status, 0, pair.output);
    const red = run('python3', ['-c', 'import sys, numpy as n; from PIL import Image\n'
      + 'a = n.asarray(Image.open(sys.argv[1])).astype(int); r = (abs(a - [225, 40, 30]).sum(2) < 9)\n'
      + 'print(a.shape[1], r[:, :480].sum() > 300, r[:, 490:].sum() > 300)', out]);
    assert.equal(red.stdout.trim(), '970 True True');
  });
});

test('crossing.py tells crossing, resting, flickering and swallowed parts apart', { skip: noImages }, () => {
  const result = run('python3', [fixture('crossing'), scripts]);
  assert.equal(result.status, 0, result.output);
  const found = JSON.parse(result.stdout);
  const kinds = name => Object.keys(found[name]).filter(kind => found[name][kind].length);
  assert.deepEqual(kinds('through'), ['crossing']);
  assert.deepEqual(kinds('ring'), ['crossing']);
  assert.deepEqual(kinds('swallowed'), ['inside']);
  assert.deepEqual(kinds('flicker'), ['crossing', 'coplanar']);
  assert.deepEqual(kinds('resting'), []);
  assert.deepEqual(kinds('apart'), []);
});

test('a Blender model is rendered, gated and checked part by part', { skip: noImages || noBlender, timeout: 180000 }, async t => {
  const dir = workspace(t);
  const inBlender = (script, blend, ...args) => run(blender, ['-b', '--factory-startup', ...(blend ? [join(dir, blend)] : []),
    '--python-exit-code', '1', '--python', script, '--', ...args]);
  const render = (blend, out, ...args) => {
    const result = inBlender(join(scripts, 'render_views.py'), blend, join(dir, 'spec.json'), join(dir, out), ...args);
    assert.equal(result.status, 0, result.output);
    return result;
  };
  const report = (blend, name, ...args) => {
    const path = join(dir, `${name}.json`);
    const result = inBlender(join(scripts, 'mesh_report.py'), blend, ...args, '--json', path);
    return { ...result, report: existsSync(path) ? json(path) : null };
  };
  const made = inBlender(fixture('scene'), null, dir);
  assert.equal(made.status, 0, made.output);

  await t.test('source and export pass the outline gate, a model without its head does not', () => {
    render('model.blend', 'source', '--scale', '2', '--angles', '35x20');
    assert.ok(existsSync(join(dir, 'source', 'angle_35x20.png')));
    const source = py('compare.py', join(dir, 'spec.json'), join(dir, 'source'));
    assert.equal(source.status, 0, source.output);
    for (const view of Object.values(json(join(dir, 'source', 'compare.json')).views)) assert.ok(view.iou > 0.98, view.iou);
    render(null, 'export', '--import', join(dir, 'model.glb'), '--style', 'wire');
    assert.equal(py('compare.py', join(dir, 'spec.json'), join(dir, 'export')).status, 0);
    render('no-head.blend', 'headless', '--style', 'clay');
    assert.equal(py('compare.py', join(dir, 'spec.json'), join(dir, 'headless')).status, 1);
    const none = py('compare.py', join(dir, 'spec.json'), join(dir, 'nowhere'));
    assert.equal(none.status, 1);
    assert.match(none.output, /no render folder .*nowhere: run render_views\.py first/);
    const edges = py('edges.py', join(dir, 'spec.json'), join(dir, 'headless'), 'front');
    assert.equal(edges.status, 0, edges.output);
    assert.match(edges.stdout, /^! .*reference only$/m);
    assert.match(edges.stdout, /row\(s\) beyond [\d.]+ mm/);
  });

  await t.test('origins sit on the traced joints', () => {
    assert.equal(py('trace.py', join(dir, 'spec.json'), join(dir, 'study')).status, 0);
    const trace = ['--trace', join(dir, 'study', 'trace.json')];
    const good = report('model.blend', 'approved', '--strict', '--crossings', '--origins', 'Arm.L=shoulder.L,Leg.L=hip.L', ...trace);
    assert.equal(good.status, 0, good.output);
    assert.equal(good.report.origins['Arm.L'].axes_tested, 3);
    assert.deepEqual(good.report.mirror_error_mm, { 'Arm.L': 0, 'Leg.L': 0 });
    assert.equal(good.report.bounds[0][2], 0);
    const moved = report('crossing.blend', 'origins', '--origins', 'Arm.L=shoulder.L', ...trace);
    assert.equal(moved.status, 1);
    assert.match(moved.stdout, /ORIGIN Arm\.L is 100\.\d mm from shoulder\.L/);
  });

  await t.test('crossing and swallowed parts fail until they are allowed', () => {
    const result = report('crossing.blend', 'crossing', '--crossings');
    assert.equal(result.status, 1, result.output);
    assert.deepEqual(result.report.contacts.crossing.map(c => [c.a, c.b]), [['Arm.L', 'Body']]);
    assert.deepEqual(result.report.contacts.inside.map(c => [c.a, c.b]), [['Pearl', 'Head']]);
    const allowed = report('crossing.blend', 'allowed', '--crossings', '--allow', 'Arm.L:Body,Head:Pearl');
    assert.equal(allowed.status, 0, allowed.output);
    assert.equal(report('crossing.blend', 'patterns', '--crossings', '--allow', 'Arm.*:Body,Head:P*').status, 0);
    assert.notEqual(report('crossing.blend', 'nobody', '--crossings', '--allow', 'Wing.*:Body').status, 0);
    assert.equal(report('crossing.blend', 'not-own', '--crossings', '--allow-own').status, 1, 'only shells of one object');
    const rooted = report('own.blend', 'rooted', '--crossings');
    assert.equal(rooted.status, 1);
    assert.deepEqual(rooted.report.contacts.crossing.map(c => [c.a, c.b]), [['Jaw#1', 'Jaw#2']]);
    assert.equal(report('own.blend', 'own', '--crossings', '--allow-own').status, 0);
    const exported = report(null, 'exported', '--import', join(dir, 'model.glb'), '--crossings');
    assert.equal(exported.status, 0, exported.output);
    assert.equal(exported.report.objects.length, 6);
  });

  await t.test('approved parts are protected one by one', () => {
    const baseline = ['--baseline', join(dir, 'approved.json')];
    assert.equal(report('crossing.blend', 'same', ...baseline, '--protect', 'Head,Body').status, 0);
    const changed = report('changed.blend', 'changed', ...baseline, '--protect', 'Head,Body');
    assert.equal(changed.status, 1);
    assert.deepEqual(changed.report.findings,
      ['PROTECTED Head changed (shape, topology or materials)', 'PROTECTED Head was moved, turned or scaled']);
    const gone = report('no-head.blend', 'gone', ...baseline, '--protect', 'Head');
    assert.equal(gone.status, 1);
    assert.match(gone.stdout, /PROTECTED Head is missing/);
  });
});

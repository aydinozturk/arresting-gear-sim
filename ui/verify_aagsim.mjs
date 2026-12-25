// JS tasarim motorunu (ui/aagsim.js) Python modeliyle (aagsim/) karsilastirir.
//   python3 ui/aagsim_fixtures.py && node ui/verify_aagsim.mjs
// Bir sayi bile toleransi asarsa cikis kodu 1: yayin akisi durur.
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';
import { defaultDesign, mergeDesign, simulate, cycleTime, recoverySteps, recoverySummary,
         FAULT_KINDS, faultPatch, faultTimes, runoutFor, speedBin } from './aagsim.js';

const HERE = dirname(fileURLToPath(import.meta.url));
const fx = JSON.parse(readFileSync(join(HERE, 'aagsim_fixtures.json'), 'utf8'));
const REL = 1e-6;          // goreli tolerans
let bad = 0, checked = 0;

function close(a, b) {
  if (typeof a === 'boolean' || typeof b === 'boolean') return a === b;
  const s = Math.max(Math.abs(a), Math.abs(b), 1e-3);
  return Math.abs(a - b) / s <= REL || Math.abs(a - b) < 1e-9;
}
function cmp(where, a, b) {
  checked++;
  if (!close(a, b)) { bad++; console.log('  FARK', where, 'python=', b, 'js=', a); }
}
function deepEq(where, a, b) {
  if (Array.isArray(b)) { b.forEach((v, i) => deepEq(where + '[' + i + ']', a[i], v)); return; }
  if (b !== null && typeof b === 'object') {
    for (const k of new Set([...Object.keys(a), ...Object.keys(b)])) {
      if (!(k in a) || !(k in b)) { bad++; console.log('  ALAN EKSIK', where + '.' + k); continue; }
      deepEq(where + '.' + k, a[k], b[k]);
    }
    return;
  }
  checked++;
  if (a !== b) { bad++; console.log('  FARK', where, 'python=', b, 'js=', a); }
}

deepEq('default_design', defaultDesign(), fx.default_design);

console.log('durum'.padEnd(28), 'kacis'.padStart(8), 'g'.padStart(6), 'RMS'.padStart(6), 'v0_est'.padStart(8), ' en buyuk goreli fark');
for (const c of fx.cases) {
  const d = mergeDesign(defaultDesign(), c.patch);
  const r = simulate(d);
  const before = bad;
  let worst = 0;
  const track = (w, a, b) => {
    if (typeof a === 'number' && typeof b === 'number') {
      const s = Math.max(Math.abs(a), Math.abs(b), 1e-3); worst = Math.max(worst, Math.abs(a - b) / s);
    }
    cmp(c.name + ' ' + w, a, b);
  };
  for (const k in c.metrics) track('metrics.' + k, r.metrics[k], c.metrics[k]);
  for (const k in c.sizing) track('sizing.' + k, r.sizing[k], c.sizing[k]);
  for (const k in c.energy) {
    const a = r.energy[k], b = c.energy[k];
    if (k.endsWith('balance_err')) { checked++; if (Math.abs(a - b) > 1e-6) { bad++; console.log('  FARK', c.name, k, b, a); } }
    else track('energy.' + k, a, b);
  }
  checked++;
  const evA = r.events.map(e => e[1]).join(','), evB = c.events.map(e => e[1]).join(',');
  if (evA !== evB) { bad++; console.log('  OLAY FARKI', c.name, evB, '<>', evA); }
  checked++;
  if (r.fail_reasons.join(',') !== c.fail.join(',')) { bad++; console.log('  SONUC FARKI', c.name, c.fail, r.fail_reasons); }
  const ct = cycleTime(d, r);
  track('cycle', ct.total, c.cycle);
  const m = r.metrics;
  console.log(c.name.padEnd(28), m.runout.toFixed(2).padStart(8), m.peak_g.toFixed(3).padStart(6),
    m.track_rms.toFixed(3).padStart(6), m.v0_est.toFixed(3).padStart(8), ' ', worst.toExponential(1),
    bad > before ? ' <-- FARK' : '');
}

const rows = [...recoverySteps(defaultDesign(), fx.recovery.n)];
fx.recovery.rows.forEach((b, i) => {
  cmp('recovery[' + i + '].cycle', rows[i].cycle, b.cycle);
  cmp('recovery[' + i + '].temp_peak', rows[i].temp_peak, b.temp_peak);
  cmp('recovery[' + i + '].runout', rows[i].runout, b.runout);
});
const s = recoverySummary(defaultDesign(), rows, 45.0);
cmp('recovery.temp_max', s.temp_max, fx.recovery.summary.temp_max);
cmp('recovery.max_cycle', s.max_cycle, fx.recovery.summary.max_cycle);

// ariza ani taramasi yamalari ve surekli hiz cizelgesi
deepEq('fault_kinds.keys', FAULT_KINDS.map(k => k[0]), fx.fault_kinds.map(k => k[0]));
for (const [k] of FAULT_KINDS) deepEq('fault_patch.' + k, faultPatch(k, 0.35), fx.fault_patches[k]);
deepEq('fault_times', faultTimes(2.6, 0.05), fx.fault_times);
const sc = mergeDesign(defaultDesign(), { sched: { runout_mode: 'interp' } }).sched;
for (const [v, b] of fx.runout_probe) cmp('runout_for(' + v + ')', runoutFor(sc, v, speedBin(sc, v)), b);

console.log('\n' + checked + ' sayi karsilastirildi, ' + bad + ' fark (goreli tolerans ' + REL + ')');
process.exit(bad ? 1 : 0);

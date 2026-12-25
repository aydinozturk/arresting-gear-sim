// aagsim — iki milli tasarim simulatorunun JavaScript portu.
// aagsim/params.py, plant.py, rt.py, control.py, sim.py, cycle.py ile ayni denklemler,
// ayni sira. Tasarim nesnesi Python'daki params.to_dict() ciktisiyla AYNI yapida:
// designs/*.json dosyalari burada dogrudan kullanilabilir.
// Dogrulama: python3 ui/aagsim_fixtures.py && node ui/verify_aagsim.mjs

const SIDES = ['port', 'stbd'];

// ============================================================ parametreler
function grid(f) {
  const g = [];
  for (let i = 0; i < 4; i++) { const r = []; for (let j = 0; j < 4; j++) r.push(f(i, j)); g.push(r); }
  return g;
}

export function defaultDesign() {
  return {
    ac: { mass: 22000.0, entry_speed: 65.0, offset: 0.0, thrust: 100.0e3, thrust_cut_time: -1.0,
          idle_thrust: 10.0e3, roll_resist: 6.0e3 },
    deck: { half_span: 15.0 },
    cable: { k_cable: 8.0e5, c_cable: 2.0e4, k_shock: 6.0e5, c_shock_ref: 1.2e5, w_ref: 18000.0,
             shock_exp: 1.0, shock_k_exp: 1.0, scheduling: 'scheduled' },
    shaft: { radius: 0.55, inertia: 600.0, friction: 240.0 },
    twister: { k_max: 23.6, plate_min: 0.25, plate_rate: 0.10, water_mass: 1500.0, cp: 4186.0,
               t_ambient: 30.0, t_max: 90.0, k_temp_coeff: -0.002, cooling_tau: 600.0 },
    motor: { kt: 60.0, r_ph: 0.008, l_ph: 0.8e-3, i_max: 3750.0, t_max: 220.0e3, ripple_amp: 0.0,
             ripple_elec_mult: 2.0, pole_pairs: 4 },
    brake: { t_max: 250.0e3, tau: 0.06, w_smooth: 0.5 },
    pcs: { shared: true, v_nom: 6500.0, v_max: 7500.0, v_chop: 7000.0, r_chop: 0.05, c_bank: 1.5 },
    sched: {
      weight_edges: [14000.0, 18000.0, 22000.0],
      speed_edges: [56.0, 64.0, 72.0],
      runout_by_speed: [66.0, 82.0, 97.0, 101.0],
      runout_mode: 'bins',
      kp: grid((i, j) => 6.0e3 + 4.0e3 * i + 1.5e3 * j),
      ki: grid((i, j) => 9.0e3 + 6.0e3 * i + 2.0e3 * j),
      plate_by_weight: [0.40, 0.60, 1.0, 1.0],
      assist_by_weight: [0.9, 0.7, 0.5, 0.0],
    },
    ctrl: {
      base_dt: 2.0e-4, inner_mode: 'bandwidth', inner_bandwidth: 400.0, overrun_policy: 'skip',
      estimator: 'encoder', encoder_counts: 0, x_engage: 6.0, x_ramp: 28.0, s_offset_snap: 1.5,
      x_snap: 18.0, snap_window: 60, xdot_tau: 0.010, integ_clamp: 2.0, decel_cap: 1.3,
      stretch_comp: true, dsdx_floor: 0.15, wdot_tau: 0.004, assist_until: 28.0, lateral: 'equal',
      brake_routing: true, thrust_assumed: 100.0e3, fault_detect_delay: 0.020, twister_detect: true,
      bsc_takeover_delay: 0.020, seed: 20261223,
      tasks: {
        supervisor: task('supervisor', 1.0 / 100.0, 120e-6, 20e-6),
        trajectory: task('trajectory', 1.0 / 500.0, 80e-6, 15e-6),
        aec: task('aec', 1.0 / 1000.0, 150e-6, 30e-6),
        bsc: task('bsc', 1.0 / 1000.0, 100e-6, 20e-6),
        inner: task('inner', 1.0 / 10000.0, 25e-6, 5e-6),
      },
      links: {
        inverter: { name: 'inverter', latency: 0.0, jitter: 0.0, dropout: 0.0 },
        brake: { name: 'brake', latency: 0.0, jitter: 0.0, dropout: 0.0 },
      },
    },
    faults: { pcs_loss_time: -1.0, motor_fail_time: -1.0, motor_fail_side: 'port',
              twister_fail_time: -1.0, twister_fail_side: 'port', twister_fail_frac: 0.05,
              aec_fail_time: -1.0, brake_fail_side: '', weight_est_error: 0.0 },
    limits: { peak_g: 4.5, peak_hook_load: 1.10e6, max_runout: 103.0, track_rms: 3.0,
              v_bus_max: 7500.0, peak_tension: 1.0e6 },
    cycle: { hook_release: 6.0, retract_speed: 6.0, retract_accel: 3.0, retract_tension: 5.0e3,
             retract_plate: 0.25, ready_checks: 3.0, comm_fault_prob: 0.0, comm_retry: 8.0,
             requirement: 35.0 },
    t_max: 8.0,
    twister_temp: -1.0,
  };
}

function task(name, period, exec_mean, exec_jitter) {
  return { name, period, exec_mean, exec_jitter, overrun_prob: 0.0, overrun_factor: 3.0 };
}

const clone = o => JSON.parse(JSON.stringify(o));

// Kismi tasarim birlestirme (params.from_dict ile ayni kural): grup icinde alan alan,
// diziler butun olarak degisir; ctrl.tasks / ctrl.links anahtar anahtar.
// Bilinmeyen alanlar Python'daki gibi yok sayilir, ama `warnings` dizisine yazilir.
export function mergeDesign(base, patch, warnings) {
  const d = clone(base);
  for (const g in patch) {
    if (!(g in d)) { if (warnings) warnings.push(g); continue; }
    const v = patch[g];
    if (v !== null && typeof v === 'object' && !Array.isArray(v) && typeof d[g] === 'object') {
      for (const f in v) {
        if (!(f in d[g])) { if (warnings) warnings.push(g + '.' + f); continue; }
        if (g === 'ctrl' && (f === 'tasks' || f === 'links')) {
          for (const k in v[f]) {
            const dflt = f === 'tasks' ? task(k, 1e-3, 0, 0)
                                       : { name: k, latency: 0, jitter: 0, dropout: 0 };
            d[g][f][k] = Object.assign({}, d[g][f][k] || dflt, v[f][k]);
          }
        } else d[g][f] = clone(v[f]);
      }
    } else d[g] = v;
  }
  return d;
}

export function validate(d) {
  const f = d.faults, c = d.ctrl;
  for (const n of ['motor_fail_side', 'twister_fail_side'])
    if (!SIDES.includes(f[n])) throw new Error('faults.' + n + ' = ' + f[n] + '; gecerli: port, stbd');
  if (!['', ...SIDES].includes(f.brake_fail_side))
    throw new Error("faults.brake_fail_side = " + f.brake_fail_side + "; gecerli: '', port, stbd");
  const ok = { inner_mode: ['bandwidth', 'detailed'], estimator: ['encoder', 'oracle'],
               lateral: ['equal', 'null'], overrun_policy: ['skip', 'queue'] };
  for (const n in ok) if (!ok[n].includes(c[n])) throw new Error('ctrl.' + n + ' = ' + c[n]);
  if (!['bins', 'interp'].includes(d.sched.runout_mode))
    throw new Error('sched.runout_mode = ' + d.sched.runout_mode + '; gecerli: bins, interp');
}

const cShock = (cb, m) => cb.scheduling === 'fixed' ? cb.c_shock_ref : cb.c_shock_ref * Math.pow(m / cb.w_ref, cb.shock_exp);
const kShockOf = (cb, m) => cb.scheduling === 'fixed' ? cb.k_shock : cb.k_shock * Math.pow(m / cb.w_ref, cb.shock_k_exp);
export function weightBin(s, m) { let n = 0; for (const e of s.weight_edges) if (m > e) n++; return n; }
export function speedBin(s, v) { let n = 0; for (const e of s.speed_edges) if (v > e) n++; return n; }
export function speedCenters(e) {
  const w0 = e.length >= 2 ? e[1] - e[0] : 8.0, w1 = e.length >= 2 ? e[e.length - 1] - e[e.length - 2] : 8.0;
  const c = [e[0] - w0 / 2.0];
  for (let i = 1; i < e.length; i++) c.push((e[i - 1] + e[i]) / 2.0);
  c.push(e[e.length - 1] + w1 / 2.0);
  return c;
}
// Kestirilen hiz icin hedef kacis (params.Schedule.runout_for ile ayni).
export function runoutFor(s, v, sb) {
  const r = s.runout_by_speed;
  if (s.runout_mode !== 'interp' || r.length < 2) return r[sb];
  const c = speedCenters(s.speed_edges);
  if (v <= c[0]) return r[0];
  for (let i = 1; i < c.length; i++) if (v <= c[i]) return r[i - 1] + (r[i] - r[i - 1]) * (v - c[i - 1]) / (c[i] - c[i - 1]);
  return r[r.length - 1];
}

// ============================================================ plant
const IX = 0, IV = 1, IVB0 = 2, IVB1 = 3, IECH = 4, IETHR = 5, IEROLL = 6;
const NCOMMON = 7;
const SD = 0, W = 1, Z = 2, I = 3, TH = 4, TB = 5, EWT = 6, EMOT = 7, ERL = 8, EDMP = 9, EFR = 10, EBR = 11;
const NSIDE = 12, NSTATE = NCOMMON + 2 * NSIDE;
const base = k => NCOMMON + NSIDE * k;

function sideGeometry(x, y0, b) {
  const lp0 = b - y0, ls0 = b + y0;
  return [Math.sqrt(x * x + lp0 * lp0), Math.sqrt(x * x + ls0 * ls0), lp0, ls0];
}

class Plant {
  constructor(d) {
    this.d = d;
    const ac = d.ac, cb = d.cable;
    this.b = d.deck.half_span;
    this.m = ac.mass;
    this.y0 = ac.offset;
    if (Math.abs(this.y0) >= 0.9 * this.b) throw new Error('kaciklik makara mesafesine cok yakin');
    const mEst = ac.mass + d.faults.weight_est_error;
    this.c_shock = cShock(cb, mEst);
    this.k_shock = kShockOf(cb, mEst);
    const wb = weightBin(d.sched, mEst);
    this.plate = [d.sched.plate_by_weight[wb], d.sched.plate_by_weight[wb]];
    const temp = d.twister_temp < 0 ? d.twister.t_ambient : d.twister_temp;
    this.k_temp = 1.0 + d.twister.k_temp_coeff * (temp - d.twister.t_ambient);
    this.k_fault = [1.0, 1.0];
    this.brake_ok = SIDES.map(s => s !== d.faults.brake_fail_side);
    this.pcs_ok = true;
    const sh = d.pcs.shared;
    this.c_bus = sh ? [d.pcs.c_bank, d.pcs.c_bank] : [d.pcs.c_bank / 2, d.pcs.c_bank / 2];
    this.r_chop = sh ? d.pcs.r_chop : 2.0 * d.pcs.r_chop;
    const y = new Array(NSTATE).fill(0.0);
    y[IV] = d.ac.entry_speed; y[IVB0] = d.pcs.v_nom; y[IVB1] = d.pcs.v_nom;
    this.y = y;
    this.rep = { tension: [0, 0], hook: 0, lateral: 0, t_wt: [0, 0], t_mot: [0, 0], t_brake: [0, 0],
                 p_mot: [0, 0], p_chop: 0, thrust: d.ac.thrust };
  }
  kWt(k) { return this.d.twister.k_max * this.plate[k] * this.k_temp * this.k_fault[k]; }
  thrust(t) {
    const ac = this.d.ac;
    return (ac.thrust_cut_time >= 0.0 && t >= ac.thrust_cut_time) ? ac.idle_thrust : ac.thrust;
  }
  tension(y, k, pay, paydot) {
    const cb = this.d.cable, o = base(k);
    const dd = pay - y[o + SD] - y[o + Z];
    const rel = paydot - this.d.shaft.radius * y[o + W];
    const cs = this.c_shock;
    const num = cb.k_cable * dd + cb.c_cable * rel + (cb.c_cable * this.k_shock / cs) * y[o + Z];
    let t = num / (1.0 + cb.c_cable / cs);
    if (t < 0.0) t = 0.0;
    const zdot = (t - this.k_shock * y[o + Z]) / cs;
    return [t, zdot, rel];
  }
  deriv(y, u, tNow) {
    const d = this.d, ac = d.ac, sh = d.shaft, mo = d.motor, br = d.brake, pc = d.pcs, cb = d.cable;
    const dy = new Array(NSTATE).fill(0.0);
    const x = y[IX], v = y[IV];
    const [lp, ls, lp0, ls0] = sideGeometry(x, this.y0, this.b);
    const ls_ = [lp, ls], l0_ = [lp0, ls0], latDir = [lp0, -ls0];
    let fHook = 0.0, fLat = 0.0;
    const pBus = [0.0, 0.0];
    const r = this.rep;
    for (let k = 0; k < 2; k++) {
      const o = base(k);
      const l = ls_[k];
      const pay = l - l0_[k];
      const cx = x / l;
      const paydot = cx * v;
      const [ten, zdot, rel] = this.tension(y, k, pay, paydot);
      fHook += ten * cx;
      fLat += ten * latDir[k] / l;
      dy[o + Z] = zdot;

      const w = y[o + W], i = y[o + I];
      const vb = Math.max(50.0, (pc.shared || k === 0) ? y[IVB0] : y[IVB1]);
      const emf = mo.kt * w;
      const on = u.motor_on[k] && this.pcs_ok;
      let vApp;
      if (!on) {
        dy[o + I] = -i / 2.0e-3;
        vApp = 0.0;
      } else if (d.ctrl.inner_mode === 'bandwidth') {
        const wc = 2.0 * Math.PI * d.ctrl.inner_bandwidth;
        const icmd = Math.max(-mo.i_max, Math.min(mo.i_max, u.i_cmd[k]));
        dy[o + I] = wc * (icmd - i);
        vApp = emf - (mo.l_ph * dy[o + I] + mo.r_ph * i);
        vApp = Math.max(0.0, Math.min(vb, vApp));
      } else {
        vApp = Math.max(0.0, Math.min(vb, emf - u.u_volt[k]));
        dy[o + I] = (emf - vApp - mo.r_ph * i) / mo.l_ph;
      }
      let ripple = 1.0;
      if (mo.ripple_amp !== 0.0)
        ripple = 1.0 + mo.ripple_amp * Math.sin(mo.ripple_elec_mult * mo.pole_pairs * y[o + TH]);
      const tMot = mo.kt * i * ripple;
      const tWt = this.kWt(k) * w * Math.abs(w);
      const tFr = sh.friction * w;
      const tb = y[o + TB];
      const tBr = tb > 0.0 ? tb * Math.tanh(w / br.w_smooth) : 0.0;

      dy[o + TH] = w;
      dy[o + SD] = sh.radius * w;
      dy[o + W] = (ten * sh.radius - tWt - tMot - tFr - tBr) / sh.inertia;
      const bcmd = this.brake_ok[k] ? Math.max(0.0, Math.min(br.t_max, u.brake_cmd[k])) : 0.0;
      dy[o + TB] = (bcmd - tb) / br.tau;

      pBus[k] = on ? vApp * i : 0.0;
      dy[o + EWT] = tWt * w;
      dy[o + EMOT] = on ? emf * i * ripple : 0.0;
      dy[o + ERL] = on ? mo.r_ph * i * i : 0.0;
      const rz = rel - zdot;
      dy[o + EDMP] = cb.c_cable * (rz * rz) + this.c_shock * zdot * zdot;
      dy[o + EFR] = tFr * w;
      dy[o + EBR] = tBr * w;

      r.tension[k] = ten; r.t_wt[k] = tWt; r.t_mot[k] = tMot; r.t_brake[k] = tBr; r.p_mot[k] = emf * i;
    }
    const thr = this.thrust(tNow);
    const fRoll = v > 0.0 ? ac.roll_resist : 0.0;
    dy[IX] = v;
    dy[IV] = (thr - fHook - fRoll) / this.m;

    let pChopTot = 0.0;
    const buses = pc.shared ? [0] : [0, 1];
    for (const bi of buses) {
      const idx = bi === 0 ? IVB0 : IVB1;
      const vb = Math.max(50.0, y[idx]);
      const pIn = pc.shared ? (pBus[0] + pBus[1]) : pBus[bi];
      const pChop = vb > pc.v_chop ? (vb - pc.v_chop) * vb / this.r_chop : 0.0;
      pChopTot += pChop;
      dy[idx] = (pIn - pChop) / (this.c_bus[bi] * vb);
    }
    if (pc.shared) dy[IVB1] = dy[IVB0];
    dy[IECH] = pChopTot;
    dy[IETHR] = thr * v;
    dy[IEROLL] = fRoll * v;
    r.hook = fHook; r.lateral = fLat; r.p_chop = pChopTot; r.thrust = thr;
    return dy;
  }
  step(dt, u, tNow) {
    const y = this.y, n = NSTATE;
    const k1 = this.deriv(y, u, tNow);
    const y2 = new Array(n), y3 = new Array(n), y4 = new Array(n);
    for (let j = 0; j < n; j++) y2[j] = y[j] + 0.5 * dt * k1[j];
    const k2 = this.deriv(y2, u, tNow + 0.5 * dt);
    for (let j = 0; j < n; j++) y3[j] = y[j] + 0.5 * dt * k2[j];
    const k3 = this.deriv(y3, u, tNow + 0.5 * dt);
    for (let j = 0; j < n; j++) y4[j] = y[j] + dt * k3[j];
    const k4 = this.deriv(y4, u, tNow + dt);
    const s6 = dt / 6.0;
    for (let j = 0; j < n; j++) y[j] += s6 * (k1[j] + 2.0 * k2[j] + 2.0 * k3[j] + k4[j]);
    const im = this.d.motor.i_max;
    for (let k = 0; k < 2; k++) { const o = base(k); y[o + I] = Math.max(-im, Math.min(im, y[o + I])); }
    y[IVB0] = Math.max(50.0, y[IVB0]);
    y[IVB1] = Math.max(50.0, y[IVB1]);
    this.deriv(y, u, tNow + dt);
  }
  energy() {
    const d = this.d, y = this.y;
    const ke0 = 0.5 * this.m * d.ac.entry_speed * d.ac.entry_speed;
    const ke = 0.5 * this.m * y[IV] * y[IV];
    const [lp, ls, lp0, ls0] = sideGeometry(y[IX], this.y0, this.b);
    const pays = [lp - lp0, ls - ls0];
    let rot = 0.0, spring = 0.0, mag = 0.0;
    const keys = ['E_wt', 'E_mot', 'E_rloss', 'E_damp', 'E_fric', 'E_brake'];
    const e = {}; for (const k of keys) e[k] = 0.0;
    const side = [];
    for (let k = 0; k < 2; k++) {
      const o = base(k);
      rot += 0.5 * d.shaft.inertia * y[o + W] * y[o + W];
      const dd = pays[k] - y[o + SD] - y[o + Z];
      const ddp = Math.max(0.0, dd);
      spring += 0.5 * d.cable.k_cable * ddp * ddp + 0.5 * this.k_shock * y[o + Z] * y[o + Z];
      mag += 0.5 * d.motor.l_ph * y[o + I] * y[o + I];
      const s = { E_wt: y[o + EWT], E_mot: y[o + EMOT], E_rloss: y[o + ERL], E_damp: y[o + EDMP],
                  E_fric: y[o + EFR], E_brake: y[o + EBR] };
      side.push(s);
      for (const kk of keys) e[kk] += s[kk];
    }
    const vn = d.pcs.v_nom;
    let cap0 = 0.0;
    for (const c of (d.pcs.shared ? this.c_bus.slice(0, 1) : this.c_bus)) cap0 += 0.5 * c * vn * vn;
    const cap = d.pcs.shared ? 0.5 * this.c_bus[0] * y[IVB0] * y[IVB0]
      : 0.5 * this.c_bus[0] * y[IVB0] * y[IVB0] + 0.5 * this.c_bus[1] * y[IVB1] * y[IVB1];
    return Object.assign({ ke0, ke, rot, spring, E_thrust: y[IETHR], E_roll: y[IEROLL], E_chop: y[IECH],
                           cap_delta: cap - cap0, magnetic: mag, side }, e);
  }
}

// ============================================================ rt
// Tohumlu uretec: Python'daki Mersenne Twister'dan FARKLI. Yalnizca yurutme
// jitter'i ve baglanti kaybinda kullanilir; varsayilan ayarlarda (yurutme sureleri
// taban adimdan kisa, baglantilar gecikmesiz) sonucu etkilemez.
function rngFor(str) {
  let h = 2166136261 >>> 0;
  for (let i = 0; i < str.length; i++) { h ^= str.charCodeAt(i); h = Math.imul(h, 16777619) >>> 0; }
  let a = h || 1;
  const random = () => {
    a = (a + 0x6D2B79F5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
  return { random, uniform: (lo, hi) => lo + (hi - lo) * random() };
}

class DelayLink {
  constructor(spec, rng) { this.spec = spec; this.rng = rng; this.q = []; this.last = null; this.drops = 0; this.sent = 0; }
  send(t, value) {
    const s = this.spec;
    this.sent++;
    if (s.dropout > 0.0 && this.rng.random() < s.dropout) { this.drops++; return; }
    let lat = s.latency;
    if (s.jitter > 0.0) lat += this.rng.uniform(-s.jitter, s.jitter);
    if (s.latency <= 0.0 && s.jitter <= 0.0) { this.last = [t, value]; return; }
    this.q.push([t + Math.max(0.0, lat), t, value]);
  }
  recv(t, dflt) {
    if (this.q.length) {
      const keep = [];
      for (const [a, st, v] of this.q) {
        if (a <= t + 1e-12) { if (this.last === null || st >= this.last[0]) this.last = [st, v]; }
        else keep.push([a, st, v]);
      }
      this.q = keep;
    }
    return this.last === null ? dflt : this.last[1];
  }
}

class Sensors {
  constructor(plant, d) {
    this.plant = plant; this.d = d;
    const n = d.ctrl.encoder_counts;
    this.qa = n > 0 ? 2.0 * Math.PI / n : 0.0;
  }
  q(a) { return this.qa <= 0.0 ? a : this.qa * Math.floor(a / this.qa); }
  drumPayout(k) { return this.d.shaft.radius * this.q(this.plant.y[base(k) + TH]); }
  omega(k) { return this.plant.y[base(k) + W]; }
  current(k) { return this.plant.y[base(k) + I]; }
  brakeTorque(k) {
    const tb = this.plant.y[base(k) + TB];
    return tb > 0 ? tb * Math.tanh(this.plant.y[base(k) + W] / this.d.brake.w_smooth) : 0.0;
  }
  vbus(k) { return this.plant.y[(this.d.pcs.shared || k === 0) ? IVB0 : IVB1]; }
  truth() { const y = this.plant.y; return [y[IX], y[IV], this.plant.y0]; }
}

class Task {
  constructor(spec, fn, rng) {
    this.spec = spec; this.fn = fn; this.rng = rng;
    this.next_release = 0.0; this.pending = []; this.prev_finish = 0.0;
    this.misses = 0; this.releases = 0; this.max_latency = 0.0; this.sum_latency = 0.0;
    this.skipped = 0; this.alive = true;
  }
  execTime() {
    const s = this.spec;
    let e = s.exec_mean;
    if (s.exec_jitter > 0.0) e += this.rng.uniform(-s.exec_jitter, s.exec_jitter);
    if (s.overrun_prob > 0.0 && this.rng.random() < s.overrun_prob) e *= s.overrun_factor;
    return Math.max(0.0, e);
  }
}

class Scheduler {
  constructor(d, tasks, applyState, applyOutput) {
    this.skip = d.ctrl.overrun_policy === 'skip';
    this.tasks = tasks; this.applyState = applyState; this.applyOutput = applyOutput;
  }
  task(name) { return this.tasks.find(tk => tk.spec.name === name) || null; }
  step(t) {
    for (const tk of this.tasks) {
      if (tk.pending.length) {
        const still = [];
        for (const [at, out] of tk.pending) {
          if (at <= t + 1e-12) this.applyOutput(out, at); else still.push([at, out]);
        }
        tk.pending = still;
      }
    }
    for (const tk of this.tasks) {
      while (t + 1e-12 >= tk.next_release) {
        const rel = tk.next_release;
        tk.next_release += tk.spec.period;
        if (!tk.alive) continue;
        if (this.skip && tk.prev_finish > rel + 1e-12) { tk.skipped++; tk.misses++; continue; }
        const [state, out] = tk.fn(rel);
        if (state) this.applyState(state);
        const dur = tk.execTime();
        const start = rel > tk.prev_finish ? rel : tk.prev_finish;
        const finish = start + dur;
        tk.prev_finish = finish;
        const lat = finish - rel;
        if (lat > tk.spec.period) tk.misses++;
        tk.releases++;
        tk.sum_latency += lat;
        tk.max_latency = Math.max(tk.max_latency, lat);
        if (out && Object.keys(out).length) tk.pending.push([finish, out]);
      }
    }
  }
  report() {
    const r = {};
    for (const tk of this.tasks) r[tk.spec.name] = {
      releases: tk.releases, deadline_misses: tk.misses, skipped: tk.skipped,
      max_latency_us: tk.max_latency * 1e6,
      mean_latency_us: tk.releases ? tk.sum_latency / tk.releases * 1e6 : 0.0,
    };
    return r;
  }
}

// ============================================================ kontrol
export function refProfile(x, v0, xf, xEng, xRamp) {
  const aNom = v0 * v0 / (2.0 * Math.max(1.0, xf - 0.5 * (xEng + xRamp)));
  if (x < xEng) return [v0, 0.0];
  if (x < xRamp) {
    const f = (x - xEng) / (xRamp - xEng);
    const v2 = v0 * v0 - aNom * (x - xEng) * (x - xEng) / (xRamp - xEng);
    return [Math.sqrt(Math.max(0.0, v2)), aNom * f];
  }
  const v2 = v0 * v0 - aNom * (xRamp - xEng) - 2.0 * aNom * (x - xRamp);
  return [Math.sqrt(Math.max(0.0, v2)), aNom];
}

function offsetFromPayouts(sp, ss, b) {
  const s = sp + ss;
  if (s <= 1e-6) return 0.0;
  return ((sp + b) * (sp + b) - (ss + b) * (ss + b)) / (2.0 * s);
}

class Controller {
  constructor(d, sensors) {
    this.d = d; this.sn = sensors;
    const c = d.ctrl, mo = d.motor;
    const wc = 2.0 * Math.PI * c.inner_bandwidth;
    this.kp_i = mo.l_ph * wc;
    this.ki_i = mo.r_ph * wc;
    this.m_est = d.ac.mass + d.faults.weight_est_error;
    this.wbin = weightBin(d.sched, this.m_est);
    this.plate = d.sched.plate_by_weight[this.wbin];
    this.alpha = d.sched.assist_by_weight[this.wbin];
    this.b = d.deck.half_span;
    this.integ = 0.0;
    this.prev_w = [0.0, 0.0];
    this.wdot_f = [0.0, 0.0];
    this.delta = [0.0, 0.0];
    this.prev_delta = [0.0, 0.0];
    this.ddelta_f = [0.0, 0.0];
    const cb = d.cable;
    this.k_c = cb.k_cable;
    this.k_sh = kShockOf(cb, this.m_est);
    this.c_sh = cShock(cb, this.m_est);
    this.z_hat = [0.0, 0.0];
    this.snap = false;
    this.final = false;
    this.prev_x = 0.0;
    this.xdot_f = 0.0;
    this.work = 0.0;
    this.buf = [];
    this.v0_est = 0.0;
    this.y0_est = 0.0;
    this.y0_latched = false;
    this.runout_target = d.sched.runout_by_speed[d.sched.runout_by_speed.length - 1];
    this.kp = 0.0; this.ki = 0.0;
    this.sbin = -1;
    this.integ_i = [0.0, 0.0];
    this.pcs_down = false;
    this.motor_down = [false, false];
    this.twister_down = [false, false];
    this.bsc_active = false;
    this.bsc_t0 = -1.0;
    this.mode = 'READY';
    this.v_ref = d.ac.entry_speed;
    this.i_cmd = [0.0, 0.0];
    this.brake_cmd = [0.0, 0.0];
    this.t_cmd = [0.0, 0.0];
    this.u_volt = [0.0, 0.0];
    this.aec_last_out = 0.0;
    this.links = null;
    this._ten_est = [0.0, 0.0];
  }

  estimate() {
    if (this.d.ctrl.estimator === 'oracle') return this.sn.truth();
    const b = this.b;
    const sp = this.sn.drumPayout(0) + this.delta[0];
    const ss = this.sn.drumPayout(1) + this.delta[1];
    const y0 = this.y0_latched ? this.y0_est : 0.0;
    const l0 = [b - y0, b + y0];
    const xs = [], ls = [];
    const s2 = [sp, ss];
    for (let k = 0; k < 2; k++) {
      const l = Math.max(l0[k], s2[k] + l0[k]);
      ls.push(l);
      xs.push(Math.sqrt(Math.max(0.0, l * l - l0[k] * l0[k])));
    }
    const x = 0.5 * (xs[0] + xs[1]);
    const r = this.d.shaft.radius;
    const xx = Math.max(x, 0.5);
    let sum = 0;
    for (let k = 0; k < 2; k++) sum += r * this.sn.omega(k) * ls[k] / xx;
    return [x, 0.5 * sum, y0];
  }

  offsetSnapshot(st) {
    if (this.y0_latched || this.d.ctrl.estimator === 'oracle') return;
    const sp = this.sn.drumPayout(0) + this.delta[0];
    const ss = this.sn.drumPayout(1) + this.delta[1];
    if (sp + ss >= this.d.ctrl.s_offset_snap) {
      let y0 = offsetFromPayouts(sp, ss, this.b);
      y0 = Math.max(-0.8 * this.b, Math.min(0.8 * this.b, y0));
      st.y0_est = y0; st.y0_latched = true;
      this.y0_est = y0; this.y0_latched = true;
    }
  }

  v0FromWindow() {
    const buf = this.buf, n = buf.length;
    let tm = 0, xm = 0;
    for (const p of buf) tm += p[0]; tm /= n;
    for (const p of buf) xm += p[1]; xm /= n;
    let sxx = 0, sxy = 0;
    for (const p of buf) sxx += (p[0] - tm) * (p[0] - tm);
    for (const p of buf) sxy += (p[0] - tm) * (p[1] - xm);
    const slope = sxy / Math.max(sxx, 1e-12);
    const wMid = buf[Math.floor(n / 2)][2];
    return Math.sqrt(Math.max(0.0, slope * slope + 2.0 * wMid / this.m_est));
  }

  kEst(k) {
    const kk = this.d.twister.k_max * this.plate;
    return this.twister_down[k] ? kk * this.d.faults.twister_fail_frac : kk;
  }

  taskSupervisor(t) {
    const d = this.d, f = d.faults, dl = d.ctrl.fault_detect_delay;
    const st = {};
    st.pcs_down = 0.0 <= f.pcs_loss_time && t >= f.pcs_loss_time + dl;
    const md = [false, false];
    if (f.motor_fail_time >= 0.0 && t >= f.motor_fail_time + dl) md[f.motor_fail_side === 'port' ? 0 : 1] = true;
    st.motor_down = md;
    const td = [false, false];
    if (d.ctrl.twister_detect && f.twister_fail_time >= 0.0 && t >= f.twister_fail_time + dl)
      td[f.twister_fail_side === 'port' ? 0 : 1] = true;
    st.twister_down = td;
    if (!this.bsc_active && t - this.aec_last_out > d.ctrl.bsc_takeover_delay && t > 0.05) {
      st.bsc_active = true; st.bsc_t0 = t;
    }
    return [st, {}];
  }

  taskTrajectory(t) {
    const c = this.d.ctrl;
    const [x, v] = this.estimate();
    if (!this.snap) return [{}, { v_ref: v }];
    const [vr] = refProfile(x, this.v0_est, this.runout_target, c.x_engage, c.x_ramp);
    return [{}, { v_ref: vr }];
  }

  law(t) {
    const d = this.d, c = d.ctrl, sh = d.shaft, mo = d.motor;
    const st = {};
    const dt = c.tasks.aec.period;
    const w = [this.sn.omega(0), this.sn.omega(1)];
    const a = dt / (c.wdot_tau + dt);
    const wdot_f = [0, 1].map(k => this.wdot_f[k] + a * ((w[k] - this.prev_w[k]) / dt - this.wdot_f[k]));
    st.prev_w = w;
    st.wdot_f = wdot_f;
    if (c.stretch_comp && c.estimator === 'encoder') {
      const dl = [], tenEst = [], zh = [];
      for (let k = 0; k < 2; k++) {
        const tMot = mo.kt * this.sn.current(k);
        const tq = (sh.inertia * wdot_f[k] + this.kEst(k) * w[k] * Math.abs(w[k]) + tMot
                    + sh.friction * w[k] + this.sn.brakeTorque(k));
        const tk = Math.max(0.0, tq / sh.radius);
        tenEst.push(tk);
        const z = this.z_hat[k] + dt * (tk - this.k_sh * this.z_hat[k]) / this.c_sh;
        zh.push(z);
        dl.push(tk / this.k_c + z);
      }
      this._ten_est = tenEst;
      st.z_hat = zh; this.z_hat = zh;
      const dd = [0, 1].map(k => this.ddelta_f[k] + a * ((dl[k] - this.prev_delta[k]) / dt - this.ddelta_f[k]));
      st.delta = dl; st.prev_delta = dl.slice(); st.ddelta_f = dd;
      this.delta = dl; this.ddelta_f = dd;
    }
    this.offsetSnapshot(st);
    const [x, v, y0] = this.estimate();
    const ax = dt / (c.xdot_tau + dt);
    const xdot_f = this.xdot_f + ax * ((x - this.prev_x) / dt - this.xdot_f);
    st.prev_x = x; st.xdot_f = xdot_f;
    if (!this.final && c.estimator === 'encoder' && c.stretch_comp) {
      const b = this.b;
      let fHook = 0.0;
      const l0s = [b - y0, b + y0];
      for (let k = 0; k < 2; k++) {
        const l = Math.sqrt(x * x + l0s[k] * l0s[k]);
        fHook += this._ten_est[k] * x / Math.max(l, 1e-6);
      }
      st.work = this.work + (fHook - c.thrust_assumed) * Math.max(0.0, x - this.prev_x);
      this.work = st.work;
      this.buf.push([t, x, this.work]);
      if (this.buf.length > c.snap_window) this.buf.shift();
    }

    let v0New = null;
    const twoStage = c.estimator === 'encoder' && c.stretch_comp;
    if (!twoStage && !this.snap && x >= c.x_engage) {
      v0New = v;
      st.snap = true; st.final = true; st.mode = 'ARREST';
      this.snap = true; this.final = true;
    } else if (twoStage && !this.snap && x >= c.x_engage && this.buf.length >= 10) {
      v0New = this.v0FromWindow();
      st.snap = true; st.mode = 'ARREST';
      this.snap = true;
    } else if (twoStage && this.snap && !this.final && x >= c.x_snap) {
      v0New = this.v0FromWindow();
      st.final = true;
      this.final = true;
    }
    if (v0New !== null) {
      const sb = speedBin(d.sched, v0New);
      st.v0_est = v0New; st.sbin = sb; st.runout_target = runoutFor(d.sched, v0New, sb);
      st.kp = d.sched.kp[this.wbin][sb]; st.ki = d.sched.ki[this.wbin][sb];
      this.v0_est = v0New; this.sbin = sb;
      this.runout_target = st.runout_target;
      this.kp = st.kp; this.ki = st.ki;
    }

    const tq = [0.0, 0.0];
    if (this.snap) {
      const aRef = refProfile(x, this.v0_est, this.runout_target, c.x_engage, c.x_ramp)[1];
      const fReq = this.m_est * aRef + c.thrust_assumed;
      const b = this.b;
      const l0 = [b - y0, b + y0];
      const l = [0, 1].map(k => Math.sqrt(x * x + l0[k] * l0[k]));
      const cx = [0, 1].map(k => x / l[k]);
      const cy = [0, 1].map(k => l0[k] / l[k]);
      let ten;
      if (c.lateral === 'null') {
        const den = Math.max(c.dsdx_floor * 0.5, cx[0] * cy[1] + cx[1] * cy[0]);
        ten = [fReq * cy[1] / den, fReq * cy[0] / den];
      } else {
        const tt = fReq / Math.max(c.dsdx_floor, cx[0] + cx[1]);
        ten = [tt, tt];
      }
      const e = v - this.v_ref;
      const fb = this.kp * e + this.ki * this.integ;
      const aNom = this.v0_est * this.v0_est / (2.0 * Math.max(1.0, this.runout_target - 0.5 * (c.x_engage + c.x_ramp)));
      const fCap = this.m_est * c.decel_cap * aNom + c.thrust_assumed;
      for (let k = 0; k < 2; k++) {
        const tWt = this.kEst(k) * w[k] * Math.abs(w[k]);
        tq[k] = ten[k] * sh.radius - tWt + fb;
        const capK = ten[k] * (fCap / Math.max(fReq, 1.0)) * sh.radius - tWt;
        tq[k] = Math.min(tq[k], capK);
      }
      const capHi = mo.t_max + (c.brake_routing ? d.brake.t_max : 0.0);
      const sat = [0, 1].some(k => tq[k] > capHi || tq[k] < -mo.t_max);
      let integ = this.integ;
      if (x >= c.x_ramp && (!sat || (e < 0.0 && tq[0] > 0) || (e > 0.0 && tq[0] < 0)))
        integ = Math.max(-c.integ_clamp, Math.min(c.integ_clamp, this.integ + e * dt));
      st.integ = integ;
    }
    if (this.alpha > 0.0 && x < c.assist_until)
      for (let k = 0; k < 2; k++) if (wdot_f[k] > 0.0) tq[k] -= this.alpha * sh.inertia * wdot_f[k];

    const iCmd = [0.0, 0.0], brk = [0.0, 0.0];
    for (let k = 0; k < 2; k++) {
      const avail = !(this.pcs_down || this.motor_down[k]);
      let tm;
      if (avail) {
        tm = Math.max(-mo.t_max, Math.min(mo.t_max, tq[k]));
        const rest = tq[k] - tm;
        if (c.brake_routing) brk[k] = Math.max(0.0, rest);
      } else {
        tm = 0.0;
        brk[k] = Math.max(0.0, tq[k]);
      }
      iCmd[k] = tm / mo.kt;
    }
    return [st, { i_cmd: iCmd, brake_cmd: brk, t_cmd: tq }];
  }

  taskAec(t) { const [st, out] = this.law(t); out._aec = true; return [st, out]; }
  taskBsc(t) { if (!this.bsc_active) return [{}, {}]; return this.law(t); }

  taskInner(t) {
    const mo = this.d.motor, dt = this.d.ctrl.tasks.inner.period;
    const icmd = this.links.inverter.recv(t, [0.0, 0.0]);
    const us = [], ints = [];
    for (let k = 0; k < 2; k++) {
      const i = this.sn.current(k);
      const emf = mo.kt * this.sn.omega(k);
      const ic = Math.max(-mo.i_max, Math.min(mo.i_max, icmd[k]));
      const e = ic - i;
      const raw = this.kp_i * e + this.ki_i * this.integ_i[k];
      const vb = this.sn.vbus(k);
      const u = Math.max(emf - vb, Math.min(emf, raw));
      let integ = this.integ_i[k];
      if (Math.abs(raw - u) < 1e-9 || (raw - u) * e < 0.0) integ += e * dt;
      us.push(u); ints.push(integ);
    }
    return [{ integ_i: ints }, { u_volt: us }];
  }

  applyState(st) { for (const k in st) this[k] = st[k]; }
  applyOutput(out, t) {
    if (out._aec) { this.aec_last_out = t; }
    for (const k in out) {
      if (k === '_aec') continue;
      this[k] = out[k];
      if (k === 'i_cmd') this.links.inverter.send(t, out[k]);
      else if (k === 'brake_cmd') this.links.brake.send(t, out[k]);
    }
  }
}

// ============================================================ simulasyon
function checkLimits(m, lim) {
  const r = [];
  if (!m.stopped) r.push('durmadi');
  if (m.runout > lim.max_runout) r.push('runout');
  if (m.peak_g > lim.peak_g) r.push('g');
  if (m.peak_hook_load > lim.peak_hook_load) r.push('kanca');
  if (m.peak_tension > lim.peak_tension) r.push('gerilim');
  if (m.track_rms > lim.track_rms) r.push('RMS');
  if (m.vbus_max > lim.v_bus_max) r.push('bara');
  return r;
}

export const TRACE_KEYS = ['t', 'x', 'v', 'v_ref', 'v_est', 'g', 'hook', 'ten_p', 'ten_s', 'w_p', 'w_s',
  'tmot_p', 'tmot_s', 'tbr_p', 'tbr_s', 'twt_p', 'twt_s', 'vbus', 'lateral', 'bsc', 'snap'];

export function simulate(d, traceEvery = 0) {
  validate(d);
  const c = d.ctrl;
  const rngf = name => rngFor(c.seed + ':' + name);
  const plant = new Plant(d);
  const sn = new Sensors(plant, d);
  const ctrl = new Controller(d, sn);
  const links = { inverter: new DelayLink(c.links.inverter, rngf('link_inverter')),
                  brake: new DelayLink(c.links.brake, rngf('link_brake')) };
  ctrl.links = links;
  const ts = c.tasks;
  const tasks = [
    new Task(ts.supervisor, t => ctrl.taskSupervisor(t), rngf('supervisor')),
    new Task(ts.trajectory, t => ctrl.taskTrajectory(t), rngf('trajectory')),
    new Task(ts.aec, t => ctrl.taskAec(t), rngf('aec')),
    new Task(ts.bsc, t => ctrl.taskBsc(t), rngf('bsc')),
  ];
  if (c.inner_mode !== 'bandwidth') tasks.push(new Task(ts.inner, t => ctrl.taskInner(t), rngf('inner')));
  const sched = new Scheduler(d, tasks, st => ctrl.applyState(st), (o, t) => ctrl.applyOutput(o, t));
  const u = { i_cmd: [0.0, 0.0], u_volt: [0.0, 0.0], motor_on: [true, true], brake_cmd: [0.0, 0.0] };
  const f = d.faults;
  const events = [];
  const marks = [];          // yalnizca tezgah icin: kestirim anlari (Python'da yok)
  const trace = {}; for (const k of TRACE_KEYS) trace[k] = [];

  const dt = c.base_dt;
  let t = 0.0, n = 0;
  const pk = { hook: 0.0, a: 0.0, ten: [0, 0], lat: 0.0, tmot: [0, 0], tmot_neg: [0, 0], pmot: [0, 0],
               pmot_neg: [0, 0], tbr: [0, 0], twt: [0, 0], w: [0, 0], pchop: 0.0, imax: [0, 0] };
  let sq = 0, nsq = 0;
  let vbusMax = d.pcs.v_nom, vbusMin = d.pcs.v_nom;
  const flags = { pcs: false, motor: false, twister: false, aec: false };
  let snapSeen = false, finalSeen = false;

  while (t < d.t_max) {
    let y = plant.y;
    if (y[IV] <= 0.0) break;
    if (!flags.pcs && 0.0 <= f.pcs_loss_time && f.pcs_loss_time <= t) {
      plant.pcs_ok = false; flags.pcs = true; events.push([t, 'PCS_KAYBI']);
    }
    if (!flags.motor && 0.0 <= f.motor_fail_time && f.motor_fail_time <= t) {
      u.motor_on[SIDES.indexOf(f.motor_fail_side)] = false; flags.motor = true;
      events.push([t, 'MOTOR_ARIZASI_' + f.motor_fail_side]);
    }
    if (!flags.twister && 0.0 <= f.twister_fail_time && f.twister_fail_time <= t) {
      plant.k_fault[SIDES.indexOf(f.twister_fail_side)] = f.twister_fail_frac; flags.twister = true;
      events.push([t, 'TURBIN_ARIZASI_' + f.twister_fail_side]);
    }
    if (!flags.aec && 0.0 <= f.aec_fail_time && f.aec_fail_time <= t) {
      sched.task('aec').alive = false; flags.aec = true; events.push([t, 'AEC_COKTU']);
    }
    const wasBsc = ctrl.bsc_active;
    sched.step(t);
    if (ctrl.bsc_active && !wasBsc) events.push([t, 'BSC_DEVRALDI']);
    if (ctrl.snap && !snapSeen) { snapSeen = true; marks.push([t, 'snap', plant.y[IX], ctrl.v0_est]); }
    if (ctrl.final && !finalSeen) { finalSeen = true; marks.push([t, 'final', plant.y[IX], ctrl.v0_est]); }

    const icmd = links.inverter.recv(t, [0.0, 0.0]);
    const bcmd = links.brake.recv(t, [0.0, 0.0]);
    u.i_cmd[0] = icmd[0]; u.i_cmd[1] = icmd[1];
    u.brake_cmd[0] = bcmd[0]; u.brake_cmd[1] = bcmd[1];
    u.u_volt[0] = ctrl.u_volt[0]; u.u_volt[1] = ctrl.u_volt[1];

    plant.step(dt, u, t);
    t += dt;
    n++;

    y = plant.y;
    const r = plant.rep;
    pk.hook = Math.max(pk.hook, r.hook);
    const a = (r.hook + (y[IV] > 0 ? d.ac.roll_resist : 0.0) - r.thrust) / plant.m;
    pk.a = Math.max(pk.a, a);
    pk.lat = Math.max(pk.lat, Math.abs(r.lateral));
    pk.pchop = Math.max(pk.pchop, r.p_chop);
    for (let k = 0; k < 2; k++) {
      pk.ten[k] = Math.max(pk.ten[k], r.tension[k]);
      pk.tmot[k] = Math.max(pk.tmot[k], r.t_mot[k]);
      pk.tmot_neg[k] = Math.min(pk.tmot_neg[k], r.t_mot[k]);
      pk.pmot[k] = Math.max(pk.pmot[k], r.p_mot[k]);
      pk.pmot_neg[k] = Math.min(pk.pmot_neg[k], r.p_mot[k]);
      pk.tbr[k] = Math.max(pk.tbr[k], r.t_brake[k]);
      pk.twt[k] = Math.max(pk.twt[k], r.t_wt[k]);
      pk.w[k] = Math.max(pk.w[k], y[base(k) + W]);
      pk.imax[k] = Math.max(pk.imax[k], Math.abs(y[base(k) + I]));
    }
    if (y[IX] > c.x_engage) { const e = y[IV] - ctrl.v_ref; sq += e * e; nsq++; }
    const vb = Math.max(y[IVB0], y[IVB1]);
    vbusMax = Math.max(vbusMax, vb);
    vbusMin = Math.min(vbusMin, Math.min(y[IVB0], y[IVB1]));
    if (traceEvery && n % traceEvery === 0) {
      const T = trace;
      T.t.push(t); T.x.push(y[IX]); T.v.push(y[IV]); T.v_ref.push(ctrl.v_ref);
      T.v_est.push(ctrl.estimate()[1]); T.g.push(a / 9.81);
      T.hook.push(r.hook); T.ten_p.push(r.tension[0]); T.ten_s.push(r.tension[1]);
      T.w_p.push(y[base(0) + W]); T.w_s.push(y[base(1) + W]);
      T.tmot_p.push(r.t_mot[0]); T.tmot_s.push(r.t_mot[1]);
      T.tbr_p.push(r.t_brake[0]); T.tbr_s.push(r.t_brake[1]);
      T.twt_p.push(r.t_wt[0]); T.twt_s.push(r.t_wt[1]);
      T.vbus.push(vb); T.lateral.push(r.lateral);
      T.bsc.push(ctrl.bsc_active ? 1 : 0); T.snap.push(ctrl.final ? 2 : (ctrl.snap ? 1 : 0));
    }
  }

  const y = plant.y;
  const en = plant.energy();
  const diss = en.E_wt + en.E_mot + en.E_damp + en.E_roll + en.E_fric + en.E_brake;
  en.balance_err = ((en.ke0 + en.E_thrust) - (en.ke + en.rot + en.spring + diss)) / Math.max(1.0, en.ke0);
  en.elec_balance_err = (en.E_mot - (en.cap_delta + en.E_chop + en.E_rloss + en.magnetic)) / Math.max(1.0, en.ke0);
  en.shares = {};
  for (const k of ['E_wt', 'E_mot', 'E_brake', 'E_damp', 'E_fric', 'E_roll']) en.shares[k] = diss > 0 ? en[k] / diss : 0.0;
  en.shares.E_chop = diss > 0 ? en.E_chop / diss : 0.0;

  const m = {
    stopped: y[IV] <= 0.0,
    runout: y[IX],
    t_stop: t,
    peak_hook_load: pk.hook,
    peak_g: pk.a / 9.81,
    peak_tension: Math.max(...pk.ten),
    peak_lateral: pk.lat,
    track_rms: nsq ? Math.sqrt(sq / nsq) : 0.0,
    vbus_max: vbusMax,
    vbus_min: vbusMin,
    v0_est: ctrl.v0_est,
    y0_est: ctrl.y0_est,
    speed_bin: ctrl.sbin,
    weight_bin: ctrl.wbin,
    plate: ctrl.plate,
    assist: ctrl.alpha,
    runout_target: ctrl.runout_target,
    bsc_active: ctrl.bsc_active,
    twister_share: en.shares.E_wt,
  };
  const [lp, ls, lp0, ls0] = sideGeometry(y[IX], plant.y0, plant.b);
  const sizing = {
    motor_torque_brake_kNm: Math.max(...pk.tmot) / 1e3,
    motor_torque_assist_kNm: -Math.min(...pk.tmot_neg) / 1e3,
    motor_power_regen_MW: Math.max(...pk.pmot) / 1e6,
    motor_power_motoring_MW: -Math.min(...pk.pmot_neg) / 1e6,
    motor_current_A: Math.max(...pk.imax),
    brake_torque_kNm: Math.max(...pk.tbr) / 1e3,
    brake_energy_MJ: Math.max(en.side[0].E_brake, en.side[1].E_brake) / 1e6,
    twister_torque_kNm: Math.max(...pk.twt) / 1e3,
    twister_energy_MJ: Math.max(en.side[0].E_wt, en.side[1].E_wt) / 1e6,
    shaft_speed_rpm: Math.max(...pk.w) * 60 / (2 * Math.PI),
    chopper_power_MW: pk.pchop / 1e6,
    chopper_energy_MJ: en.E_chop / 1e6,
    cable_tension_kN: Math.max(...pk.ten) / 1e3,
    vbus_max_V: vbusMax,
    payout_m: Math.max(lp - lp0, ls - ls0),
  };
  const fail = checkLimits(m, d.limits);
  return { metrics: m, sizing, energy: en, tasks: sched.report(), events, marks, trace,
           fail_reasons: fail, ok: fail.length === 0 };
}

// ============================================================ cevrim
export function retract(d, payout, plateRet) {
  const cy = d.cycle, sh = d.shaft, mo = d.motor, tw = d.twister;
  const p = plateRet === undefined ? cy.retract_plate : plateRet;
  const k = tw.k_max * Math.max(tw.plate_min, p);
  const r = sh.radius;
  const torque = v => { const w = v / r; return k * w * w + sh.friction * w + cy.retract_tension * r; };
  let v = cy.retract_speed;
  if (torque(v) > mo.t_max) {
    const A = k, B = sh.friction, C = cy.retract_tension * r - mo.t_max;
    const disc = B * B - 4 * A * C;
    const w = A > 0 ? (-B + Math.sqrt(Math.max(0.0, disc))) / (2 * A) : -C / B;
    v = Math.max(0.1, w * r);
  }
  if (payout <= 0.0) return { t: 0.0, v, torque: 0.0, power: 0.0, e_wt: 0.0 };
  const t = payout / v + v / cy.retract_accel;
  const tq = torque(v);
  const w = v / r;
  return { t, v, torque: tq, power: tq * w, e_wt: k * w * w * w * (payout / v) };
}

export function cycleTime(d, res, plateNext, rng) {
  const cy = d.cycle, tw = d.twister, m = res.metrics;
  const payout = res.sizing.payout_m;
  const pArr = m.plate;
  const pRet = Math.max(tw.plate_min, cy.retract_plate);
  const pNext = plateNext === undefined ? pArr : plateNext;
  const tPlate1 = Math.abs(pArr - pRet) / tw.plate_rate;
  const rr = retract(d, payout, pRet);
  const tPlate2 = Math.abs(pRet - pNext) / tw.plate_rate;
  const resid = Math.max(0.0, tPlate2 - rr.t);
  let faults = 0;
  if (rng && cy.comm_fault_prob > 0.0) while (rng.random() < cy.comm_fault_prob && faults < 5) faults++;
  const parts = { arrest: m.t_stop, release: Math.max(cy.hook_release, tPlate1), retract: rr.t,
                  plate_wait: resid, ready: cy.ready_checks, comm_retry: faults * cy.comm_retry };
  let total = 0; for (const k in parts) total += parts[k];
  return { total, parts, retract: rr };
}

export const DEFAULT_SEQUENCE = [
  [22000, 65, 0.0], [20000, 62, 1.5], [16000, 60, -1.0], [24000, 58, 0.5], [12000, 56, 2.0],
  [21000, 64, -2.0], [18000, 61, 0.0],
];

// Iletisim hatasi uretecleri Python'dan farklidir: comm_fault_prob > 0 ise dizi Python'la
// birebir ayni olmaz (istatistik olarak ayni). Varsayilan (0) birebir aynidir.
export function* recoverySteps(d, n = 28, interval = 45.0, sequence, seed = 1) {
  const seq = sequence || DEFAULT_SEQUENCE;
  const rng = rngFor('recovery:' + seed);
  const tw = d.twister;
  const temp = [tw.t_ambient, tw.t_ambient];
  const cap = tw.water_mass * tw.cp;
  for (let i = 0; i < n; i++) {
    const [mass, v, y0] = seq[i % seq.length];
    const nxt = seq[(i + 1) % seq.length];
    const di = mergeDesign(d, { ac: { mass, entry_speed: v, offset: y0 } });
    di.twister_temp = Math.max(temp[0], temp[1]);
    const r = simulate(di);
    const wbNext = weightBin(d.sched, nxt[0] + d.faults.weight_est_error);
    const ct = cycleTime(di, r, d.sched.plate_by_weight[wbNext], rng);
    for (let k = 0; k < 2; k++) temp[k] += (r.energy.side[k].E_wt + ct.retract.e_wt) / cap;
    yield { i: i + 1, mass, speed: v, offset: y0, ok: r.ok, fail: r.fail_reasons.join(','),
            runout: r.metrics.runout, peak_g: r.metrics.peak_g, cycle: ct.total, parts: ct.parts,
            temp_peak: Math.max(temp[0], temp[1]), temp_start: di.twister_temp };
    for (let k = 0; k < 2; k++)
      temp[k] = tw.t_ambient + (temp[k] - tw.t_ambient) * Math.exp(-interval / tw.cooling_tau);
  }
}

export function recoverySummary(d, rows, interval) {
  const n = rows.length;
  return {
    n, interval,
    all_ok: rows.every(r => r.ok),
    max_cycle: Math.max(...rows.map(r => r.cycle)),
    mean_cycle: rows.reduce((s, r) => s + r.cycle, 0) / n,
    cycle_req: d.cycle.requirement,
    cycle_ok: rows.every(r => r.cycle <= d.cycle.requirement),
    rate_ok: rows.every(r => r.cycle <= interval),
    temp_max: Math.max(...rows.map(r => r.temp_peak)),
    temp_ok: rows.every(r => r.temp_peak <= d.twister.t_max),
  };
}

export const FAULTS = [
  ['arıza yok', {}],
  ['PCS kaybı t=0.3 s', { faults: { pcs_loss_time: 0.3 } }],
  ['PCS kaybı t=1.2 s', { faults: { pcs_loss_time: 1.2 } }],
  ['iskele motoru t=0.3 s', { faults: { motor_fail_time: 0.3, motor_fail_side: 'port' } }],
  ['iskele türbini t=0.3 s', { faults: { twister_fail_time: 0.3, twister_fail_side: 'port' } }],
  ['iskele türbini, TANINMAZ', { faults: { twister_fail_time: 0.3, twister_fail_side: 'port' }, ctrl: { twister_detect: false } }],
  ['AEC çökmesi t=0.5 s', { faults: { aec_fail_time: 0.5 } }],
  ['iskele freni yok + PCS 0.3 s', { faults: { brake_fail_side: 'port', pcs_loss_time: 0.3 } }],
  ['ağırlık −4000 kg', { faults: { weight_est_error: -4000.0 } }],
];

// Ariza ani taramasi (study.FAULT_KINDS / fault_patch ile ayni).
export const FAULT_KINDS = [
  ['pcs', 'PCS (güç sistemi) kaybı'],
  ['aec', 'AEC çökmesi → BSC'],
  ['motor', 'iskele motoru / inverteri'],
  ['twister', 'iskele su türbini (tanınıyor)'],
  ['twister_hidden', 'iskele su türbini (TANINMAZ)'],
  ['pcs_nobrake', 'PCS kaybı + iskele freni yok'],
];
export function faultPatch(kind, t) {
  const f = { pcs_loss_time: -1.0, motor_fail_time: -1.0, twister_fail_time: -1.0, aec_fail_time: -1.0 };
  const ctrl = { twister_detect: true };
  if (kind === 'pcs') f.pcs_loss_time = t;
  else if (kind === 'aec') f.aec_fail_time = t;
  else if (kind === 'motor') { f.motor_fail_time = t; f.motor_fail_side = 'port'; }
  else if (kind === 'twister' || kind === 'twister_hidden') { f.twister_fail_time = t; f.twister_fail_side = 'port'; ctrl.twister_detect = kind === 'twister'; }
  else if (kind === 'pcs_nobrake') { f.pcs_loss_time = t; f.brake_fail_side = 'port'; }
  else throw new Error('ariza turu ' + kind);
  return { faults: f, ctrl };
}
export function faultTimes(tEnd = 2.6, step = 0.05) {
  const n = Math.round(tEnd / step), out = [];
  for (let i = 0; i <= n; i++) out.push(Math.round(i * step * 1e6) / 1e6);
  return out;
}

export { SIDES };

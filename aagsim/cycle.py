"""Geri sarma, cevrim suresi ve ardisik inis (recovery) dizisi.

Cevrim suresi (bir yakalamadan sistemin bir sonraki ucak icin "Hazir" olmasina):
    t_stop                         arrest suresi (simulasyondan)
  + max(kanca birakma, plaka -> geri sarma konumu)
  + geri sarma                     motor, su turbininin geri yondeki surtunmesine karsi
  + kalan plaka hareketi           bir sonraki ucagin plaka konumuna (geri sarmayla ortusur)
  + saglik kontrolu / "Hazir"
  + iletisim hatasi cezalari       (SAR 2022: iletisim hatalari ve yarida kalan geri sarmalar)

Su turbini isisi: her yakalamada turbin enerjisi suyu isitir; aralarda ustel soguma.
Sicaklik k katsayisini degistirir (k_temp_coeff) -> sonraki yakalamanin dinamigi degisir.
"""

import math
import random

from .params import with_
from .sim import run


def retract(d, payout, plate_ret=None):
    """Tek taraf geri sarma: (sure [s], kablo hizi [m/s], tork [N.m], guc [W], turbin enerjisi [J])."""
    cy, sh, mo, tw = d.cycle, d.shaft, d.motor, d.twister
    p = cy.retract_plate if plate_ret is None else plate_ret
    k = tw.k_max * max(tw.plate_min, p)
    r = sh.radius

    def torque(v):
        w = v / r
        return k * w * w + sh.friction * w + cy.retract_tension * r

    v = cy.retract_speed
    if torque(v) > mo.t_max:
        # k w^2 + f w + (T r - t_max) = 0
        a, b, c = k, sh.friction, cy.retract_tension * r - mo.t_max
        disc = b * b - 4 * a * c
        w = (-b + math.sqrt(max(0.0, disc))) / (2 * a) if a > 0 else -c / b
        v = max(0.1, w * r)
    if payout <= 0.0:
        return 0.0, v, 0.0, 0.0, 0.0
    t = payout / v + v / cy.retract_accel
    tq = torque(v)
    w = v / r
    e_wt = k * w * w * w * (payout / v)
    return t, v, tq, tq * w, e_wt


def cycle_time(d, res, plate_next=None, rng=None):
    cy, tw = d.cycle, d.twister
    m = res.metrics
    payout = res.sizing["payout_m"]
    p_arr = m["plate"]
    p_ret = max(tw.plate_min, cy.retract_plate)
    p_next = p_arr if plate_next is None else plate_next
    t_plate1 = abs(p_arr - p_ret) / tw.plate_rate
    t_ret, v_ret, tq, pw, e_ret = retract(d, payout, p_ret)
    t_plate2 = abs(p_ret - p_next) / tw.plate_rate
    resid = max(0.0, t_plate2 - t_ret)
    faults = 0
    if rng is not None and cy.comm_fault_prob > 0.0:
        while rng.random() < cy.comm_fault_prob and faults < 5:
            faults += 1
    parts = {
        "arrest": m["t_stop"],
        "release": max(cy.hook_release, t_plate1),
        "retract": t_ret,
        "plate_wait": resid,
        "ready": cy.ready_checks,
        "comm_retry": faults * cy.comm_retry,
    }
    return sum(parts.values()), parts, {"retract_speed": v_ret, "retract_torque": tq,
                                        "retract_power": pw, "retract_twister_energy": e_ret}


DEFAULT_SEQUENCE = [  # (kutle kg, hiz m/s, kaciklik m) — genel siniflar, gercek ucak degil
    (22000, 65, 0.0), (20000, 62, 1.5), (16000, 60, -1.0), (24000, 58, 0.5), (12000, 56, 2.0),
    (21000, 64, -2.0), (18000, 61, 0.0),
]


def recovery(d, n=28, interval=45.0, sequence=None, seed=1):
    """n ucaklik ardisik inis. interval: inisler arasi sure [s] (28 ucak / 21 dk = 45 s)."""
    seq = sequence or DEFAULT_SEQUENCE
    rng = random.Random("recovery:%d" % seed)
    tw = d.twister
    temp = [tw.t_ambient, tw.t_ambient]
    rows = []
    for i in range(n):
        mass, v, y0 = seq[i % len(seq)]
        nxt = seq[(i + 1) % len(seq)]
        di = with_(d, ac=dict(mass=mass, entry_speed=v, offset=y0))
        di.twister_temp = max(temp)
        r = run(di)
        wb_next = d.sched.weight_bin(nxt[0] + d.faults.weight_est_error)
        ct, parts, rinfo = cycle_time(di, r, d.sched.plate_by_weight[wb_next], rng)
        # isinma: arrest + geri sarma surtunmesi (taraf basina)
        cap = tw.water_mass * tw.cp
        for k in (0, 1):
            temp[k] += (r.energy["side"][k]["E_wt"] + rinfo["retract_twister_energy"]) / cap
        t_peak = max(temp)
        rows.append({"i": i + 1, "mass": mass, "speed": v, "offset": y0, "ok": r.ok,
                     "fail": ",".join(r.fail_reasons), "runout": r.metrics["runout"],
                     "peak_g": r.metrics["peak_g"], "cycle": ct, "parts": parts,
                     "temp_peak": t_peak, "temp_start": di.twister_temp})
        # bir sonraki inise kadar soguma
        for k in (0, 1):
            temp[k] = tw.t_ambient + (temp[k] - tw.t_ambient) * math.exp(-interval / tw.cooling_tau)
    summary = {
        "n": n, "interval": interval,
        "all_ok": all(r["ok"] for r in rows),
        "max_cycle": max(r["cycle"] for r in rows),
        "mean_cycle": sum(r["cycle"] for r in rows) / n,
        "cycle_req": d.cycle.requirement,
        "cycle_ok": all(r["cycle"] <= d.cycle.requirement for r in rows),
        "rate_ok": all(r["cycle"] <= interval for r in rows),
        "temp_max": max(r["temp_peak"] for r in rows),
        "temp_ok": all(r["temp_peak"] <= tw.t_max for r in rows),
    }
    return rows, summary

"""Komut satiri:  python3 -m aagsim <komut> [--design dosya.json] ...

  arrest     tek yakalama: metrik + boyutlandirma + enerji + gorev zamanlamasi
  envelope   agirlik x hiz x kaciklik zarfi: GECTI/KALDI haritasi + boyutlandirma
  faults     ariza matrisi (PCS, tek motor, tek turbin, AEC cokmesi, fren yok ...)
  faultsweep ayni arizayi yakalamanin her aninda dener; en kotu ani bulur
  recovery   ardisik inis dizisi: cevrim suresi + su turbini isinmasi
  design     varsayilan (veya verilen) tasarimi JSON olarak yaz

Ornekler:
  python3 -m aagsim arrest --mass 12000 --speed 64 --offset 3
  python3 -m aagsim arrest --fault pcs_loss_time=0.3 --set brake.t_max=150000
  python3 -m aagsim arrest --set 'sched.assist_by_weight=[1,0.9,0.7,0.3]'   # liste: tirnak icinde
  python3 -m aagsim design > designs/benim.json   # duzenleyin, sonra:
  python3 -m aagsim envelope --design designs/benim.json
"""

import argparse
import csv
import json
import os
import sys

from . import params
from .sim import run
from .study import (envelope, sizing, fault_matrix, SIZING_KEYS, FAULT_KINDS, fault_times,
                    fault_time_sweep, sweep_summary)
from .cycle import recovery, cycle_time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "aagsim")


def _num(s):
    for cast in (int, float):
        try:
            return cast(s)
        except ValueError:
            pass
    if s in ("true", "false"):
        return s == "true"
    return s


def load_design(a):
    d = params.load(a.design) if a.design else params.default_design()
    groups = {}
    for kv in a.set or []:
        key, val = kv.split("=", 1)
        grp, fld = key.split(".", 1)
        groups.setdefault(grp, {})[fld] = json.loads(val) if val[:1] in "[{" else _num(val)
    for kv in a.fault or []:
        key, val = kv.split("=", 1)
        groups.setdefault("faults", {})[key] = _num(val)
    ac = {}
    if getattr(a, "mass", None) is not None:
        ac["mass"] = a.mass
    if getattr(a, "speed", None) is not None:
        ac["entry_speed"] = a.speed
    if getattr(a, "offset", None) is not None:
        ac["offset"] = a.offset
    if ac:
        groups.setdefault("ac", {}).update(ac)
    return params.with_(d, **groups) if groups else d


def _ok(r):
    return "GECTI" if r.ok else "KALDI (" + ", ".join(r.fail_reasons) + ")"


def cmd_arrest(a):
    d = load_design(a)
    r = run(d, trace_every=a.trace_every if a.trace else 0)
    m, s, e, L = r.metrics, r.sizing, r.energy, d.limits
    print("=" * 72)
    print("  YAKALAMA  %d kg, %.1f m/s, kaciklik %.1f m" % (d.ac.mass, d.ac.entry_speed, d.ac.offset))
    print("=" * 72)
    print("  durdu              : %s  (t = %.2f s)" % (m["stopped"], m["t_stop"]))
    print("  kacis (runout)     : %7.1f m      [<= %.0f]" % (m["runout"], L.max_runout))
    print("  tepe yavaslama     : %7.2f g      [<= %.1f]" % (m["peak_g"], L.peak_g))
    print("  tepe kanca yuku    : %7.0f kN     [<= %.0f]" % (m["peak_hook_load"] / 1e3, L.peak_hook_load / 1e3))
    print("  tepe halat gerilimi: %7.0f kN     [<= %.0f]" % (m["peak_tension"] / 1e3, L.peak_tension / 1e3))
    print("  tepe yanal kuvvet  : %7.0f kN" % (m["peak_lateral"] / 1e3))
    print("  hiz izleme RMS     : %7.2f m/s    [<= %.1f]" % (m["track_rms"], L.track_rms))
    print("  DC bara tepe/dip   : %7.0f / %.0f V [<= %.0f]" % (m["vbus_max"], m["vbus_min"], L.v_bus_max))
    print()
    print("  KESTIRIM  v0 = %.2f m/s (gercek %.2f)   y0 = %.2f m (gercek %.2f)" % (
        m["v0_est"], d.ac.entry_speed, m["y0_est"], d.ac.offset))
    print("  bin (agirlik, hiz) = (%d, %d)   plaka %.2f   destek alfa %.2f   hedef kacis %.0f m" % (
        m["weight_bin"], m["speed_bin"], m["plate"], m["assist"], m["runout_target"]))
    if r.events:
        print("  OLAYLAR: " + ", ".join("%s @ %.3f s" % (n, t) for t, n in r.events))
    print()
    print("  ENERJI (giris KE %.2f MJ + itki %.2f MJ)   denge hatasi %.4f %%" % (
        e["ke0"] / 1e6, e["E_thrust"] / 1e6, 100 * e["balance_err"]))
    for k, lbl in (("E_wt", "su turbini"), ("E_mot", "motor (net mekanik)"), ("E_brake", "mekanik fren"),
                   ("E_fric", "mil surtunmesi"), ("E_damp", "halat/sonumleyici"), ("E_roll", "yuvarlanma")):
        print("    %-22s %7.2f MJ  %5.1f %%" % (lbl, e[k] / 1e6, 100 * e["shares"][k]))
    print("    %-22s %7.2f MJ" % ("-> enerji bosaltma", e["E_chop"] / 1e6))
    print("    %-22s %7.2f MJ" % ("-> kondansator degisimi", e["cap_delta"] / 1e6))
    print()
    print("  BOYUTLANDIRMA (bu yakalama icin tepe degerler)")
    for key, lbl in SIZING_KEYS:
        print("    %-40s %10.2f" % (lbl, s[key]))
    ct, parts, ri = cycle_time(d, r)
    print()
    print("  CEVRIM SURESI  %.1f s  [esik %.0f]  " % (ct, d.cycle.requirement)
          + "  ".join("%s %.1f" % (k, v) for k, v in parts.items()))
    print("    geri sarma: %.1f m/s, %.0f kN.m, %.2f MW" % (ri["retract_speed"], ri["retract_torque"] / 1e3,
                                                        ri["retract_power"] / 1e6))
    print()
    print("  GOREV ZAMANLAMASI")
    for n, t in r.tasks.items():
        print("    %-11s rel=%6d  ort=%6.1f us  max=%6.1f us  kacirma=%d" % (
            n, t["releases"], t["mean_latency_us"], t["max_latency_us"], t["deadline_misses"]))
    print("  SONUC: " + _ok(r))
    if a.trace:
        with open(a.trace, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(r.trace[0].keys()))
            w.writeheader()
            w.writerows(r.trace)
        print("  -> " + a.trace)
    return 0 if r.ok else 1


def cmd_envelope(a):
    d = load_design(a)
    masses = [float(x) for x in a.masses.split(",")]
    speeds = [float(x) for x in a.speeds.split(",")]
    offsets = [float(x) for x in a.offsets.split(",")]
    rows = envelope(d, masses, speeds, offsets,
                    progress=(lambda r: print(".", end="", flush=True, file=sys.stderr)))
    print(file=sys.stderr)
    for y0 in offsets:
        print("\nkaciklik %.1f m   (hucre: kacis m / tepe g; * = KALDI)" % y0)
        print("  kutle \\ hiz " + "".join("%14.0f" % v for v in speeds))
        for m in masses:
            cells = []
            for v in speeds:
                r = next(r for r in rows if r["mass"] == m and r["speed"] == v and r["offset"] == y0)
                cells.append("%7.1f/%4.2f%s" % (r["metrics"]["runout"], r["metrics"]["peak_g"],
                                                 " " if r["ok"] else "*"))
            print("  %10.0f  " % m + "".join("%14s" % c for c in cells))
    print("\nKALANLAR:")
    for r in rows:
        if not r["ok"]:
            m = r["metrics"]
            print("  %6.0f kg %4.0f m/s y0 %.1f : %-22s kacis %.1f g %.2f RMS %.2f kanca %.0f kN" % (
                r["mass"], r["speed"], r["offset"], ",".join(r["fail"]), m["runout"], m["peak_g"],
                m["track_rms"], m["peak_hook_load"] / 1e3))
    n_ok = sum(r["ok"] for r in rows)
    print("\n%d / %d nokta GECTI" % (n_ok, len(rows)))
    print("\nBOYUTLANDIRMA — zarfin tamaminda en buyuk deger (kutle, hiz, kaciklik):")
    sz = sizing(rows)
    for key, lbl in SIZING_KEYS:
        v, m, s_, y0 = sz[key]
        print("  %-40s %10.2f   (%5.0f kg, %2.0f m/s, %.1f m)" % (lbl, v, m, s_, y0))
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, a.csv or "envelope.csv")
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["mass", "speed", "offset", "ok", "fail", "runout", "peak_g", "hook_kN",
                    "tension_kN", "rms", "v0_est", "y0_est"] + [k for k, _ in SIZING_KEYS])
        for r in rows:
            m = r["metrics"]
            w.writerow([r["mass"], r["speed"], r["offset"], int(r["ok"]), "|".join(r["fail"]),
                        "%.2f" % m["runout"], "%.3f" % m["peak_g"], "%.1f" % (m["peak_hook_load"] / 1e3),
                        "%.1f" % (m["peak_tension"] / 1e3), "%.3f" % m["track_rms"],
                        "%.2f" % m["v0_est"], "%.2f" % m["y0_est"]]
                       + ["%.3f" % r["sizing"][k] for k, _ in SIZING_KEYS])
    print("\n-> " + os.path.relpath(path, ROOT))
    return 0


def cmd_faults(a):
    d = load_design(a)
    rows = fault_matrix(d, progress=(lambda r: print(".", end="", flush=True, file=sys.stderr)))
    print(file=sys.stderr)
    cur = None
    for r in rows:
        if r["case"] != cur:
            cur = r["case"]
            print("\n%d kg, %.0f m/s, kaciklik %.1f m" % cur)
        m = r["metrics"]
        print("  %-30s %-24s kacis %6.1f  g %.2f  RMS %5.2f  fren %4.0f kN.m" % (
            r["fault"], "GECTI" if r["ok"] else "KALDI: " + ",".join(r["fail"]),
            m["runout"], m["peak_g"], m["track_rms"], r["sizing"]["brake_torque_kNm"]))
    n_ok = sum(r["ok"] for r in rows)
    print("\n%d / %d GECTI" % (n_ok, len(rows)))
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, a.csv or "faults.csv")
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["mass", "speed", "offset", "fault", "ok", "fail", "runout", "peak_g", "rms",
                    "brake_kNm", "events"])
        for r in rows:
            m = r["metrics"]
            w.writerow(list(r["case"]) + [r["fault"], int(r["ok"]), "|".join(r["fail"]),
                                          "%.2f" % m["runout"], "%.3f" % m["peak_g"],
                                          "%.3f" % m["track_rms"],
                                          "%.1f" % r["sizing"]["brake_torque_kNm"],
                                          "|".join(r["events"])])
    print("-> " + os.path.relpath(path, ROOT))
    return 0


def cmd_faultsweep(a):
    d = load_design(a)
    times = fault_times(a.t_end, a.step)
    rows = fault_time_sweep(d, a.kind, times, progress=(lambda r: print(".", end="", flush=True, file=sys.stderr)))
    print(file=sys.stderr)
    name = dict(FAULT_KINDS)[a.kind]
    print("ARIZA ANI TARAMASI: %s  |  %d kg, %.1f m/s, kaciklik %.1f m  |  t = 0 .. %.2f s, %.2f s adim" % (
        name, d.ac.mass, d.ac.entry_speed, d.ac.offset, a.t_end, a.step))
    print("   t [s]  sonuc                  kacis   tepe g  kanca kN  gerilim kN")
    for r in rows:
        m = r["metrics"]
        print("  %6.2f  %-22s %6.1f  %6.2f  %8.0f  %10.0f" % (
            r["t"], "GECTI" if r["ok"] else "KALDI " + ",".join(r["fail"]), m["runout"], m["peak_g"],
            m["peak_hook_load"] / 1e3, m["peak_tension"] / 1e3))
    s = sweep_summary(d, rows)
    print()
    for key, lab, sc, u in (("runout", "kacis", 1, "m"), ("peak_g", "tepe g", 1, "g"),
                            ("peak_hook_load", "kanca yuku", 1e-3, "kN"), ("peak_tension", "halat gerilimi", 1e-3, "kN")):
        t, v, frac = s[key]
        print("  en kotu %-15s: t = %.2f s  ->  %.2f %s  (limitin %%%.0f'i)" % (lab, t, v * sc, u, 100 * frac))
    print("  kalinan anlar      : %d / %d  %s" % (s["n_fail"], len(rows), " ".join(
        ("%.2f-%.2f s" % sp) if sp[0] != sp[1] else ("%.2f s" % sp[0]) for sp in s["fail_spans"])))
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, a.csv or ("faultsweep-%s.csv" % a.kind))
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["t", "ok", "fail", "runout", "peak_g", "peak_hook_kN", "peak_tension_kN", "track_rms"])
        for r in rows:
            m = r["metrics"]
            w.writerow(["%.3f" % r["t"], int(r["ok"]), "|".join(r["fail"]), "%.2f" % m["runout"],
                        "%.3f" % m["peak_g"], "%.1f" % (m["peak_hook_load"] / 1e3),
                        "%.1f" % (m["peak_tension"] / 1e3), "%.3f" % m["track_rms"]])
    print("-> " + os.path.relpath(path, ROOT))
    return 0


def cmd_recovery(a):
    d = load_design(a)
    rows, s = recovery(d, n=a.n, interval=a.interval, seed=a.seed)
    print("  #   kutle  hiz   y0  sonuc            kacis  tepe g  cevrim [s]  su [C]")
    for r in rows:
        print("  %2d  %6.0f  %3.0f  %4.1f  %-15s %6.1f  %5.2f  %9.1f  %5.1f -> %5.1f" % (
            r["i"], r["mass"], r["speed"], r["offset"], "GECTI" if r["ok"] else "KALDI " + r["fail"],
            r["runout"], r["peak_g"], r["cycle"], r["temp_start"], r["temp_peak"]))
    print()
    print("  hepsi gecti        : %s" % s["all_ok"])
    print("  cevrim suresi      : en cok %.1f s, ortalama %.1f s  [esik %.0f s] -> %s" % (
        s["max_cycle"], s["mean_cycle"], s["cycle_req"], "OK" if s["cycle_ok"] else "ASILDI"))
    print("  inis araligi       : %.0f s -> %s" % (s["interval"], "yetisiyor" if s["rate_ok"] else "YETISMIYOR"))
    print("  su turbini sicaklik: en cok %.1f C [<= %.0f] -> %s" % (
        s["temp_max"], d.twister.t_max, "OK" if s["temp_ok"] else "ASILDI"))
    return 0


def cmd_design(a):
    d = load_design(a)
    json.dump(params.to_dict(d), sys.stdout, indent=2, ensure_ascii=False)
    print()
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(prog="python3 -m aagsim", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    def common(sp):
        sp.add_argument("--design", help="tasarim JSON dosyasi (kismi olabilir)")
        sp.add_argument("--set", action="append", metavar="grup.alan=deger",
                        help="tek parametre degistir, ornek: brake.t_max=150000")
        sp.add_argument("--fault", action="append", metavar="alan=deger",
                        help="ariza, ornek: pcs_loss_time=0.3")

    sp = sub.add_parser("arrest")
    common(sp)
    sp.add_argument("--mass", type=float)
    sp.add_argument("--speed", type=float)
    sp.add_argument("--offset", type=float)
    sp.add_argument("--trace", help="iz kaydi CSV yolu")
    sp.add_argument("--trace-every", type=int, default=10)
    sp.set_defaults(fn=cmd_arrest)

    sp = sub.add_parser("envelope")
    common(sp)
    sp.add_argument("--masses", default="8000,12000,16000,20000,24000")
    sp.add_argument("--speeds", default="52,60,68,76")
    sp.add_argument("--offsets", default="0,3")
    sp.add_argument("--csv")
    sp.set_defaults(fn=cmd_envelope)

    sp = sub.add_parser("faults")
    common(sp)
    sp.add_argument("--csv")
    sp.set_defaults(fn=cmd_faults)

    sp = sub.add_parser("faultsweep")
    common(sp)
    sp.add_argument("--kind", default="pcs", choices=[k for k, _ in FAULT_KINDS])
    sp.add_argument("--mass", type=float)
    sp.add_argument("--speed", type=float)
    sp.add_argument("--offset", type=float)
    sp.add_argument("--t-end", type=float, default=2.6)
    sp.add_argument("--step", type=float, default=0.05)
    sp.add_argument("--csv")
    sp.set_defaults(fn=cmd_faultsweep)

    sp = sub.add_parser("recovery")
    common(sp)
    sp.add_argument("--n", type=int, default=28)
    sp.add_argument("--interval", type=float, default=45.0)
    sp.add_argument("--seed", type=int, default=1)
    sp.set_defaults(fn=cmd_recovery)

    sp = sub.add_parser("design")
    common(sp)
    sp.set_defaults(fn=cmd_design)

    a = p.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())

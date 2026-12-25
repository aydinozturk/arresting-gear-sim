"""Tasarim calismalari: zarf taramasi, boyutlandirma, ariza matrisi, ariza ani taramasi."""

from .params import with_
from .sim import run

DEFAULT_MASSES = (8000, 12000, 16000, 20000, 24000)
DEFAULT_SPEEDS = (52, 60, 68, 76)
DEFAULT_OFFSETS = (0.0, 3.0)

SIZING_KEYS = (
    ("motor_torque_brake_kNm", "Motor torku (frenleme) [kN.m]"),
    ("motor_torque_assist_kNm", "Motor torku (destek/motorlama) [kN.m]"),
    ("motor_power_regen_MW", "Motor gucu (rejeneratif) [MW]"),
    ("motor_power_motoring_MW", "Motor gucu (motorlama) [MW]"),
    ("motor_current_A", "Motor akimi [A]"),
    ("brake_torque_kNm", "Fren torku [kN.m]"),
    ("brake_energy_MJ", "Fren enerjisi (taraf) [MJ]"),
    ("twister_torque_kNm", "Turbin torku [kN.m]"),
    ("twister_energy_MJ", "Turbin enerjisi (taraf) [MJ]"),
    ("shaft_speed_rpm", "Mil hizi [rpm]"),
    ("chopper_power_MW", "Enerji bosaltma gucu [MW]"),
    ("chopper_energy_MJ", "Enerji bosaltma enerjisi [MJ]"),
    ("cable_tension_kN", "Halat gerilimi (taraf) [kN]"),
    ("vbus_max_V", "DC bara tepe [V]"),
    ("payout_m", "Halat bosaltimi (taraf) [m]"),
)


def envelope(d, masses=DEFAULT_MASSES, speeds=DEFAULT_SPEEDS, offsets=DEFAULT_OFFSETS,
             progress=None):
    rows = []
    for y0 in offsets:
        for m in masses:
            for v in speeds:
                r = run(with_(d, ac=dict(mass=m, entry_speed=v, offset=y0)))
                rows.append({"mass": m, "speed": v, "offset": y0, "ok": r.ok,
                             "fail": r.fail_reasons, "metrics": r.metrics, "sizing": r.sizing,
                             "energy_mj": 0.5 * m * v * v / 1e6})
                if progress:
                    progress(rows[-1])
    return rows


def sizing(rows, only_ok=False):
    """Her boyutlandirma buyuklugunun zarf boyunca en buyugu (ve nerede olustugu)."""
    out = {}
    pick = [r for r in rows if r["ok"]] if only_ok else rows
    for key, _ in SIZING_KEYS:
        best = max(pick, key=lambda r: r["sizing"][key]) if pick else None
        if best:
            out[key] = (best["sizing"][key], best["mass"], best["speed"], best["offset"])
    return out


FAULTS = (
    ("ariza yok", {}),
    ("PCS kaybi t=0.3 s", dict(pcs_loss_time=0.3)),
    ("PCS kaybi t=1.2 s", dict(pcs_loss_time=1.2)),
    ("iskele motoru t=0.3 s", dict(motor_fail_time=0.3, motor_fail_side="port")),
    ("iskele turbini t=0.3 s", dict(twister_fail_time=0.3, twister_fail_side="port")),
    ("iskele turbini, TANINMAZ", dict(twister_fail_time=0.3, twister_fail_side="port")),
    ("AEC cokmesi t=0.5 s", dict(aec_fail_time=0.5)),
    ("iskele freni yok + PCS 0.3 s", dict(brake_fail_side="port", pcs_loss_time=0.3)),
    ("agirlik -4000 kg", dict(weight_est_error=-4000.0)),
)

FAULT_CASES = ((22000, 65, 0.0), (12000, 62, 0.0), (16000, 68, 3.0), (24000, 60, 0.0))


def fault_matrix(d, cases=FAULT_CASES, faults=FAULTS, progress=None):
    rows = []
    for (m, v, y0) in cases:
        for name, f in faults:
            extra = dict(ctrl=dict(twister_detect=False)) if "TANINMAZ" in name else {}
            r = run(with_(d, ac=dict(mass=m, entry_speed=v, offset=y0), faults=f, **extra))
            rows.append({"case": (m, v, y0), "fault": name, "ok": r.ok, "fail": r.fail_reasons,
                         "metrics": r.metrics, "sizing": r.sizing,
                         "events": [e[1] for e in r.events]})
            if progress:
                progress(rows[-1])
    return rows


# ---------------------------------------------------------------- ariza ani taramasi
# Ayni ariza, yakalamanin her aninda. Sabit anli ariza matrisi (t = 0.3 s, 1.2 s) en kotu
# ani kacirabiliyor: varsayilan tasarimda 10 t / 80 m/s icin PCS kaybi t = 0.3 s'de 4.6 g,
# t = 0'da 8.9 g (angajman destegi kayboluyor, tambur ataletini ucak karsiliyor).
# ui/aagsim.js FAULT_KINDS / faultPatch ile ayni.
FAULT_KINDS = (
    ("pcs", "PCS (guc sistemi) kaybi"),
    ("aec", "AEC cokmesi -> BSC"),
    ("motor", "iskele motoru / inverteri"),
    ("twister", "iskele su turbini (taniniyor)"),
    ("twister_hidden", "iskele su turbini (TANINMAZ)"),
    ("pcs_nobrake", "PCS kaybi + iskele freni yok"),
)
CLEAR_TIMED = dict(pcs_loss_time=-1.0, motor_fail_time=-1.0, twister_fail_time=-1.0, aec_fail_time=-1.0)


def fault_patch(kind, t):
    """Gecerli tasarimin zamanli arizalarini temizleyip `kind` arizasini t aninda koyar."""
    f = dict(CLEAR_TIMED)
    ctrl = dict(twister_detect=True)
    if kind == "pcs":
        f["pcs_loss_time"] = t
    elif kind == "aec":
        f["aec_fail_time"] = t
    elif kind == "motor":
        f.update(motor_fail_time=t, motor_fail_side="port")
    elif kind in ("twister", "twister_hidden"):
        f.update(twister_fail_time=t, twister_fail_side="port")
        ctrl["twister_detect"] = kind == "twister"
    elif kind == "pcs_nobrake":
        f.update(pcs_loss_time=t, brake_fail_side="port")
    else:
        raise ValueError("ariza turu %r; gecerli: %s" % (kind, ", ".join(k for k, _ in FAULT_KINDS)))
    return dict(faults=f, ctrl=ctrl)


def fault_times(t_end=2.6, step=0.05):
    n = int(round(t_end / step))
    return [round(i * step, 6) for i in range(n + 1)]


def fault_time_sweep(d, kind, times=None, progress=None):
    rows = []
    for t in (times if times is not None else fault_times()):
        r = run(with_(d, **fault_patch(kind, t)))
        rows.append({"t": t, "ok": r.ok, "fail": r.fail_reasons, "metrics": r.metrics, "sizing": r.sizing})
        if progress:
            progress(rows[-1])
    return rows


def sweep_summary(d, rows):
    """En kotu anlar ve kalinan araliklar."""
    L = d.limits
    out = {}
    for key, lim in (("runout", L.max_runout), ("peak_g", L.peak_g), ("peak_hook_load", L.peak_hook_load),
                     ("peak_tension", L.peak_tension)):
        w = max(rows, key=lambda r: r["metrics"][key])
        out[key] = (w["t"], w["metrics"][key], w["metrics"][key] / lim)
    spans, cur = [], None
    for r in rows:
        if not r["ok"]:
            cur = [r["t"], r["t"]] if cur is None else [cur[0], r["t"]]
        elif cur is not None:
            spans.append(tuple(cur)); cur = None
    if cur is not None:
        spans.append(tuple(cur))
    out["fail_spans"] = spans
    out["n_fail"] = sum(not r["ok"] for r in rows)
    return out


def speed_centers_probe(d=None):
    """Dogrulama icin: surekli hiz cizelgesinin 45..85 m/s'de verdigi hedefler."""
    from .params import default_design
    sc = (d or with_(default_design(), sched=dict(runout_mode="interp"))).sched
    return [[v / 4.0, sc.runout_for(v / 4.0, sc.speed_bin(v / 4.0))] for v in range(180, 341)]

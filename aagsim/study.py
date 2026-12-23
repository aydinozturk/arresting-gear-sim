"""Tasarim calismalari: zarf taramasi, boyutlandirma, ariza matrisi."""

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

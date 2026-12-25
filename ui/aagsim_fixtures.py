#!/usr/bin/env python3
"""Python modelinden (aagsim/) referans sonuclar uretir -> ui/aagsim_fixtures.json.

ui/verify_aagsim.mjs ayni durumlari JS motorunda (ui/aagsim.js) kosar ve
sayilari karsilastirir. Model degisirse bu betigi yeniden calistirin.

    python3 ui/aagsim_fixtures.py && node ui/verify_aagsim.mjs
"""

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from aagsim import default_design, run, with_          # noqa: E402
from aagsim import params as P                          # noqa: E402
from aagsim.cycle import cycle_time, recovery           # noqa: E402
from aagsim.study import FAULT_KINDS, fault_patch, fault_times, speed_centers_probe  # noqa: E402

CASES = [
    ("nominal", {}),
    ("12 t / 56 m/s / +3 m", {"ac": {"mass": 12000, "entry_speed": 56, "offset": 3.0}}),
    ("24 t / 72 m/s / -3 m", {"ac": {"mass": 24000, "entry_speed": 72, "offset": -3.0}}),
    ("8 t / 76 m/s", {"ac": {"mass": 8000, "entry_speed": 76}}),
    ("PCS kaybi 0.3 s", {"faults": {"pcs_loss_time": 0.3}}),
    ("sancak motoru 0.3 s", {"faults": {"motor_fail_time": 0.3, "motor_fail_side": "stbd"}}),
    ("iskele turbini 0.3 s", {"faults": {"twister_fail_time": 0.3}}),
    ("turbin taninmaz", {"faults": {"twister_fail_time": 0.3}, "ctrl": {"twister_detect": False}}),
    ("AEC cokmesi 0.5 s", {"faults": {"aec_fail_time": 0.5}}),
    ("fren yok + PCS", {"faults": {"brake_fail_side": "port", "pcs_loss_time": 0.3}}),
    ("agirlik -4000 kg", {"faults": {"weight_est_error": -4000.0}}),
    ("ayrik bara + PCS", {"pcs": {"shared": False}, "faults": {"pcs_loss_time": 0.3}}),
    ("yanal sifirlama +4 m", {"ctrl": {"lateral": "null"}, "ac": {"offset": 4.0}}),
    ("oracle", {"ctrl": {"estimator": "oracle"}}),
    ("tek asamali kestirim", {"ctrl": {"stretch_comp": False}}),
    ("enkoder 4096", {"ctrl": {"encoder_counts": 4096}}),
    ("tork dalgalanmasi %8", {"motor": {"ripple_amp": 0.08}}),
    ("itki kesme 0.5 s", {"ac": {"thrust_cut_time": 0.5}}),
    ("ayrintili akim cevrimi", {"ctrl": {"inner_mode": "detailed"}}),
    ("hafif kose tasarimi", {"sched": {"weight_edges": [10000, 14000, 18000],
                                       "plate_by_weight": [0.25, 0.4, 0.6, 1.0],
                                       "assist_by_weight": [1.0, 0.9, 0.7, 0.3]},
                             "ac": {"mass": 8000, "entry_speed": 68}}),
    ("hiz cizelgesi surekli, 20 t / 64.05", {"sched": {"runout_mode": "interp"},
                                             "ac": {"mass": 20000, "entry_speed": 64.05}}),
    ("hiz cizelgesi surekli, 12 t / 51", {"sched": {"runout_mode": "interp"},
                                          "ac": {"mass": 12000, "entry_speed": 51}}),
    ("hiz cizelgesi surekli, 26 t / 79", {"sched": {"runout_mode": "interp"},
                                          "ac": {"mass": 26000, "entry_speed": 79}}),
    ("PCS kaybi t=0, 10 t / 80", {"faults": {"pcs_loss_time": 0.0}, "ac": {"mass": 10000, "entry_speed": 80}}),
    ("AEC cokmesi t=0.15, 10 t / 80", {"faults": {"aec_fail_time": 0.15}, "ac": {"mass": 10000, "entry_speed": 80}}),
    ("fren 120 kN.m, destek yok", {"brake": {"t_max": 120e3}, "sched": {"assist_by_weight": [0, 0, 0, 0]},
                                   "faults": {"pcs_loss_time": 0.6}}),
]

METRIC_KEYS = ("stopped", "runout", "t_stop", "peak_hook_load", "peak_g", "peak_tension",
               "peak_lateral", "track_rms", "vbus_max", "vbus_min", "v0_est", "y0_est",
               "speed_bin", "weight_bin", "plate", "assist", "runout_target", "bsc_active",
               "twister_share")
ENERGY_KEYS = ("ke0", "E_wt", "E_mot", "E_brake", "E_fric", "E_damp", "E_roll", "E_chop",
               "E_thrust", "balance_err", "elec_balance_err")


def one(name, patch):
    d = P.from_dict(patch)
    r = run(d)
    ct, parts, _ = cycle_time(d, r)
    return {
        "name": name, "patch": patch,
        "metrics": {k: r.metrics[k] for k in METRIC_KEYS},
        "sizing": r.sizing,
        "energy": {k: r.energy[k] for k in ENERGY_KEYS},
        "events": [[t, n] for t, n in r.events],
        "fail": r.fail_reasons,
        "cycle": ct, "cycle_parts": parts,
    }


def main():
    out = {"default_design": P.to_dict(default_design()), "cases": []}
    for name, patch in CASES:
        out["cases"].append(one(name, patch))
        print(".", end="", flush=True, file=sys.stderr)
    rows, summ = recovery(default_design(), n=7)
    out["recovery"] = {"n": 7, "rows": [{k: r[k] for k in ("cycle", "temp_peak", "runout", "ok")}
                                        for r in rows], "summary": summ}
    # ariza ani taramasi yamalari ve surekli hiz cizelgesi: JS ile birebir ayni olmali
    out["fault_kinds"] = [list(k) for k in FAULT_KINDS]
    out["fault_patches"] = {k: fault_patch(k, 0.35) for k, _ in FAULT_KINDS}
    out["fault_times"] = fault_times(2.6, 0.05)
    out["runout_probe"] = speed_centers_probe()
    print(file=sys.stderr)
    path = os.path.join(HERE, "aagsim_fixtures.json")
    with open(path, "w") as fh:
        json.dump(out, fh, indent=1)
        fh.write("\n")
    print(path, len(out["cases"]), "durum")


if __name__ == "__main__":
    main()

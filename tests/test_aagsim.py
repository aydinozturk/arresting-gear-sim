#!/usr/bin/env python3
"""aagsim (tasarim simulatoru) dogrulama testleri.

    python3 -m unittest tests.test_aagsim -v

Bu testler gecmeden hicbir tasarim sonucuna guvenilmez: enerji korunumu, adim
yakinsamasi, determinizm, eski (tek tambur) modelle esdegerlik, kestirim dogrulugu
ve ariza davranisi.
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from dataclasses import replace

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from aagsim import default_design, run, with_, load, dump          # noqa: E402
from aagsim import params as P                                      # noqa: E402
from aagsim.plant import Plant, PlantInputs, IX, IV                 # noqa: E402

_CACHE = {}


def nominal():
    if "nom" not in _CACHE:
        _CACHE["nom"] = run(default_design())
    return _CACHE["nom"]


class Energy(unittest.TestCase):
    def test_balance_center(self):
        e = nominal().energy
        self.assertLess(abs(e["balance_err"]), 0.01)
        self.assertLess(abs(e["elec_balance_err"]), 0.02)

    def test_balance_offset_and_fault(self):
        r = run(with_(default_design(), ac=dict(offset=4.0), faults=dict(pcs_loss_time=0.5)))
        self.assertLess(abs(r.energy["balance_err"]), 0.01)
        self.assertLess(abs(r.energy["elec_balance_err"]), 0.02)


class Numerics(unittest.TestCase):
    def test_step_convergence(self):
        a = nominal().metrics
        d = default_design()
        d2 = with_(d, ctrl=dict(base_dt=d.ctrl.base_dt / 2.0))
        b = run(d2).metrics
        for k in ("runout", "peak_g", "peak_hook_load", "track_rms"):
            rel = abs(a[k] - b[k]) / max(1e-9, abs(a[k]))
            self.assertLess(rel, 0.01, "%s: %.4g -> %.4g" % (k, a[k], b[k]))

    def test_detailed_inner_loop_matches_bandwidth(self):
        a = nominal().metrics
        b = run(with_(default_design(), ctrl=dict(inner_mode="detailed"))).metrics
        for k in ("runout", "peak_g", "peak_hook_load"):
            rel = abs(a[k] - b[k]) / max(1e-9, abs(a[k]))
            self.assertLess(rel, 0.03, "%s: %.4g -> %.4g" % (k, a[k], b[k]))

    def test_determinism_in_process(self):
        self.assertEqual(json.dumps(nominal().metrics, sort_keys=True),
                         json.dumps(run(default_design()).metrics, sort_keys=True))

    def test_determinism_across_processes(self):
        code = ("import sys,json; sys.path.insert(0, %r); from aagsim import default_design, run;"
                "print(json.dumps(run(default_design()).metrics, sort_keys=True))" % ROOT)
        outs = []
        for seed in ("0", "12345"):
            env = dict(os.environ, PYTHONHASHSEED=seed)
            outs.append(subprocess.run([sys.executable, "-c", code], env=env, check=True,
                                       capture_output=True, text=True).stdout)
        self.assertEqual(outs[0], outs[1])


class LegacyEquivalence(unittest.TestCase):
    """Simetrik (kaciklik 0) iki-milli plant, eski tek-tamburlu plant ile ayni
    ucak hareketini vermeli (sabit akim, bant genisligi modu, plaka 1.0).
    Eski tambur iki tarafin TOPLAM bosaltimini sarar (w_eski = 2 w_taraf).
    Esleme: J,f,kt taraf basina 2x; k_wt 4x; halat/sonumleyici 2x; taraf akimi = eski/2."""

    def test_constant_current(self):
        from aag.params import default_config
        from aag.plant import Plant as LPlant, PlantInputs as LIn
        cfg = default_config()
        cfg.rt = replace(cfg.rt, inner_mode="bandwidth")
        d = with_(default_design(), ctrl=dict(inner_mode="bandwidth"),
                  sched=dict(plate_by_weight=[1.0, 1.0, 1.0, 1.0]))
        lp, npl = LPlant(cfg), Plant(d)
        lu, nu = LIn(), PlantInputs()
        i = 1500.0
        lu.i_cmd = i
        nu.i_cmd = [i / 2.0, i / 2.0]
        dt, t = 2e-4, 0.0
        worst = 0.0
        while t < 1.5:
            lp.step(dt, lu, t)
            npl.step(dt, nu, t)
            t += dt
            worst = max(worst, abs(lp.y[0] - npl.y[IX]), abs(lp.y[1] - npl.y[IV]))
        self.assertLess(worst, 0.05, "en buyuk x/v farki %.4f" % worst)


class Estimation(unittest.TestCase):
    def test_speed_and_offset(self):
        for (m, v, y0) in ((22000, 65, 0.0), (12000, 56, 3.0), (24000, 72, -3.0)):
            r = run(with_(default_design(), ac=dict(mass=m, entry_speed=v, offset=y0)))
            self.assertLess(abs(r.metrics["v0_est"] - v), 1.0, (m, v, y0, r.metrics["v0_est"]))
            self.assertLess(abs(r.metrics["y0_est"] - y0), 0.5, (m, v, y0, r.metrics["y0_est"]))


class Faults(unittest.TestCase):
    def test_nominal_passes(self):
        self.assertTrue(nominal().ok, nominal().fail_reasons)

    def test_pcs_loss_brake_stops(self):
        d = with_(default_design(), faults=dict(pcs_loss_time=0.3))
        with_brake = run(d)
        no_brake = run(with_(d, brake=dict(t_max=0.0)))
        self.assertTrue(with_brake.metrics["stopped"])
        self.assertLess(with_brake.metrics["runout"], d.limits.max_runout + 1.0)
        self.assertGreater(no_brake.metrics["runout"], d.limits.max_runout + 20.0)

    def test_aec_failure_bsc_takes_over(self):
        r = run(with_(default_design(), faults=dict(aec_fail_time=0.5)))
        names = [e[1] for e in r.events]
        self.assertIn("BSC_DEVRALDI", names)
        self.assertTrue(r.ok, r.fail_reasons)


class Config(unittest.TestCase):
    def test_json_roundtrip(self):
        d = with_(default_design(), brake=dict(t_max=123e3), ac=dict(mass=17000))
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, "d.json")
            dump(d, p)
            d2 = load(p)
        self.assertEqual(P.to_dict(d), P.to_dict(d2))

    def test_bad_side_name_rejected(self):
        with self.assertRaises(ValueError):
            run(with_(default_design(), faults=dict(brake_fail_side="starboard")))

    def test_partial_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, "k.json")
            with open(p, "w") as fh:
                json.dump({"brake": {"t_max": 99000}}, fh)
            d = load(p)
        self.assertEqual(d.brake.t_max, 99000)
        self.assertEqual(d.ac.mass, default_design().ac.mass)


class Schedules(unittest.TestCase):
    """Hiz siniri ucurumu: siniftaki basamak, kestirimdeki 6 cm/s'yi 0.5 g'ye cevirir."""

    def _g(self, v, mode):
        return run(with_(default_design(), ac=dict(mass=20000, entry_speed=v),
                         sched=dict(runout_mode=mode))).metrics

    def test_bins_have_cliff_interp_does_not(self):
        lo, hi = self._g(64.04, "bins"), self._g(64.10, "bins")
        self.assertEqual((lo["speed_bin"], hi["speed_bin"]), (1, 2))
        self.assertGreater(lo["peak_g"] - hi["peak_g"], 0.4)
        lo, hi = self._g(64.04, "interp"), self._g(64.10, "interp")
        self.assertLess(abs(lo["peak_g"] - hi["peak_g"]), 0.05)
        self.assertLess(abs(lo["runout_target"] - hi["runout_target"]), 0.5)

    def test_interp_hits_class_values_at_centers(self):
        sc = with_(default_design(), sched=dict(runout_mode="interp")).sched
        for v, want in ((52.0, 66.0), (60.0, 82.0), (68.0, 97.0), (76.0, 101.0), (40.0, 66.0), (90.0, 101.0)):
            self.assertAlmostEqual(sc.runout_for(v, sc.speed_bin(v)), want)

    def test_bad_runout_mode_rejected(self):
        with self.assertRaises(ValueError):
            P.validate(with_(default_design(), sched=dict(runout_mode="smooth")))


class FaultTiming(unittest.TestCase):
    """Ayni ariza, farkli an: angajman penceresinde PCS kaybi sabit anli matristen cok daha kotu."""

    def test_engagement_window_is_worst(self):
        from aagsim.study import fault_time_sweep, sweep_summary
        d = with_(default_design(), ac=dict(mass=10000, entry_speed=80))
        rows = fault_time_sweep(d, "pcs", times=[0.0, 0.3])
        self.assertGreater(rows[0]["metrics"]["peak_g"], rows[1]["metrics"]["peak_g"] + 2.0)
        s = sweep_summary(d, rows)
        self.assertEqual(s["peak_g"][0], 0.0)

    def test_patch_clears_other_timed_faults(self):
        from aagsim.study import fault_patch
        d = with_(default_design(), faults=dict(aec_fail_time=0.5, pcs_loss_time=0.3))
        f = with_(d, **fault_patch("twister_hidden", 0.2))
        self.assertEqual((f.faults.aec_fail_time, f.faults.pcs_loss_time, f.faults.twister_fail_time), (-1.0, -1.0, 0.2))
        self.assertFalse(f.ctrl.twister_detect)


if __name__ == "__main__":
    unittest.main()

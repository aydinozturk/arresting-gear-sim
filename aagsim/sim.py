"""Tek arrest: plant + gorevler + hatalar + metrikler + boyutlandirma buyuklukleri."""

import math
import random

from .params import SIDES, validate
from .plant import Plant, PlantInputs, base, IX, IV, IVB0, IVB1, W, I
from .control import Controller
from .rt import DelayLink, Sensors, Task, Scheduler


class Result:
    def __init__(self):
        self.metrics = {}
        self.sizing = {}
        self.energy = {}
        self.tasks = {}
        self.events = []
        self.trace = []
        self.fail_reasons = []

    @property
    def ok(self):
        return not self.fail_reasons


def _check(m, lim):
    r = []
    if not m["stopped"]:
        r.append("durmadi")
    if m["runout"] > lim.max_runout:
        r.append("runout")
    if m["peak_g"] > lim.peak_g:
        r.append("g")
    if m["peak_hook_load"] > lim.peak_hook_load:
        r.append("kanca")
    if m["peak_tension"] > lim.peak_tension:
        r.append("gerilim")
    if m["track_rms"] > lim.track_rms:
        r.append("RMS")
    if m["vbus_max"] > lim.v_bus_max:
        r.append("bara")
    return r


def run(d, trace_every=0):
    validate(d)
    c = d.ctrl

    def rngf(name):
        return random.Random("%d:%s" % (c.seed, name))

    plant = Plant(d)
    sn = Sensors(plant, d)
    ctrl = Controller(d, sn)
    links = {k: DelayLink(c.links[k], rngf("link_" + k)) for k in ("inverter", "brake")}
    ctrl.links = links
    ts = c.tasks
    tasks = [Task(ts["supervisor"], ctrl.task_supervisor, rngf("supervisor")),
             Task(ts["trajectory"], ctrl.task_trajectory, rngf("trajectory")),
             Task(ts["aec"], ctrl.task_aec, rngf("aec")),
             Task(ts["bsc"], ctrl.task_bsc, rngf("bsc"))]
    if c.inner_mode != "bandwidth":
        tasks.append(Task(ts["inner"], ctrl.task_inner, rngf("inner")))
    sched = Scheduler(d, tasks, ctrl.apply_state, ctrl.apply_output)
    u = PlantInputs()
    f = d.faults
    res = Result()

    dt = c.base_dt
    t = 0.0
    n = 0
    pk = {"hook": 0.0, "a": 0.0, "ten": [0.0, 0.0], "lat": 0.0, "tmot": [0.0, 0.0],
          "tmot_neg": [0.0, 0.0], "pmot": [0.0, 0.0], "pmot_neg": [0.0, 0.0],
          "tbr": [0.0, 0.0], "twt": [0.0, 0.0], "w": [0.0, 0.0], "pchop": 0.0,
          "imax": [0.0, 0.0]}
    sq = nsq = 0
    vbus_max = vbus_min = d.pcs.v_nom
    flags = {"pcs": False, "motor": False, "twister": False, "aec": False}

    while t < d.t_max:
        y = plant.y
        if y[IV] <= 0.0:
            break
        # --- ariza enjeksiyonu (gercek olay; kontrolcu ayrica tanir)
        if not flags["pcs"] and 0.0 <= f.pcs_loss_time <= t:
            plant.pcs_ok = False
            flags["pcs"] = True
            res.events.append((t, "PCS_KAYBI"))
        if not flags["motor"] and 0.0 <= f.motor_fail_time <= t:
            u.motor_on[SIDES.index(f.motor_fail_side)] = False
            flags["motor"] = True
            res.events.append((t, "MOTOR_ARIZASI_" + f.motor_fail_side))
        if not flags["twister"] and 0.0 <= f.twister_fail_time <= t:
            plant.k_fault[SIDES.index(f.twister_fail_side)] = f.twister_fail_frac
            flags["twister"] = True
            res.events.append((t, "TURBIN_ARIZASI_" + f.twister_fail_side))
        if not flags["aec"] and 0.0 <= f.aec_fail_time <= t:
            sched.task("aec").alive = False
            flags["aec"] = True
            res.events.append((t, "AEC_COKTU"))

        was_bsc = ctrl.bsc_active
        sched.step(t)
        if ctrl.bsc_active and not was_bsc:
            res.events.append((t, "BSC_DEVRALDI"))

        icmd = links["inverter"].recv(t, (0.0, 0.0))
        bcmd = links["brake"].recv(t, (0.0, 0.0))
        u.i_cmd[0], u.i_cmd[1] = icmd
        u.brake_cmd[0], u.brake_cmd[1] = bcmd
        u.u_volt[0], u.u_volt[1] = ctrl.u_volt

        plant.step(dt, u, t)
        t += dt
        n += 1

        y = plant.y
        r = plant.rep
        pk["hook"] = max(pk["hook"], r["hook"])
        a = (r["hook"] + (d.ac.roll_resist if y[IV] > 0 else 0.0) - r["thrust"]) / plant.m
        pk["a"] = max(pk["a"], a)
        pk["lat"] = max(pk["lat"], abs(r["lateral"]))
        pk["pchop"] = max(pk["pchop"], r["p_chop"])
        for k in (0, 1):
            pk["ten"][k] = max(pk["ten"][k], r["tension"][k])
            pk["tmot"][k] = max(pk["tmot"][k], r["t_mot"][k])
            pk["tmot_neg"][k] = min(pk["tmot_neg"][k], r["t_mot"][k])
            pk["pmot"][k] = max(pk["pmot"][k], r["p_mot"][k])
            pk["pmot_neg"][k] = min(pk["pmot_neg"][k], r["p_mot"][k])
            pk["tbr"][k] = max(pk["tbr"][k], r["t_brake"][k])
            pk["twt"][k] = max(pk["twt"][k], r["t_wt"][k])
            pk["w"][k] = max(pk["w"][k], y[base(k) + W])
            pk["imax"][k] = max(pk["imax"][k], abs(y[base(k) + I]))
        if y[IX] > c.x_engage:
            e = y[IV] - ctrl.v_ref
            sq += e * e
            nsq += 1
        vb = max(y[IVB0], y[IVB1])
        vbus_max = max(vbus_max, vb)
        vbus_min = min(vbus_min, min(y[IVB0], y[IVB1]))
        if trace_every and n % trace_every == 0:
            res.trace.append({
                "t": t, "x": y[IX], "v": y[IV], "v_ref": ctrl.v_ref,
                "hook": r["hook"], "ten_p": r["tension"][0], "ten_s": r["tension"][1],
                "w_p": y[base(0) + W], "w_s": y[base(1) + W],
                "tmot_p": r["t_mot"][0], "tmot_s": r["t_mot"][1],
                "tbr_p": r["t_brake"][0], "tbr_s": r["t_brake"][1],
                "twt_p": r["t_wt"][0], "twt_s": r["t_wt"][1],
                "vbus": vb, "lateral": r["lateral"]})

    y = plant.y
    en = plant.energy()
    diss = en["E_wt"] + en["E_mot"] + en["E_damp"] + en["E_roll"] + en["E_fric"] + en["E_brake"]
    en["balance_err"] = ((en["ke0"] + en["E_thrust"])
                         - (en["ke"] + en["rot"] + en["spring"] + diss)) / max(1.0, en["ke0"])
    # elektrik tarafi: motor mekanik enerjisi = kondansator + ED + bakir + manyetik
    en["elec_balance_err"] = (en["E_mot"] - (en["cap_delta"] + en["E_chop"] + en["E_rloss"]
                                             + en["magnetic"])) / max(1.0, en["ke0"])
    en["shares"] = {k: (en[k] / diss if diss > 0 else 0.0)
                    for k in ("E_wt", "E_mot", "E_brake", "E_damp", "E_fric", "E_roll")}
    en["shares"]["E_chop"] = en["E_chop"] / diss if diss > 0 else 0.0
    res.energy = en

    m = {
        "stopped": y[IV] <= 0.0,
        "runout": y[IX],
        "t_stop": t,
        "peak_hook_load": pk["hook"],
        "peak_g": pk["a"] / 9.81,
        "peak_tension": max(pk["ten"]),
        "peak_lateral": pk["lat"],
        "track_rms": math.sqrt(sq / nsq) if nsq else 0.0,
        "vbus_max": vbus_max,
        "vbus_min": vbus_min,
        "v0_est": ctrl.v0_est,
        "y0_est": ctrl.y0_est,
        "speed_bin": ctrl.sbin,
        "weight_bin": ctrl.wbin,
        "plate": ctrl.plate,
        "assist": ctrl.alpha,
        "runout_target": ctrl.runout_target,
        "bsc_active": ctrl.bsc_active,
        "twister_share": en["shares"]["E_wt"],
    }
    res.metrics = m
    res.sizing = {
        "motor_torque_brake_kNm": max(pk["tmot"]) / 1e3,
        "motor_torque_assist_kNm": -min(pk["tmot_neg"]) / 1e3,
        "motor_power_regen_MW": max(pk["pmot"]) / 1e6,
        "motor_power_motoring_MW": -min(pk["pmot_neg"]) / 1e6,
        "motor_current_A": max(pk["imax"]),
        "brake_torque_kNm": max(pk["tbr"]) / 1e3,
        "brake_energy_MJ": max(s["E_brake"] for s in en["side"]) / 1e6,
        "twister_torque_kNm": max(pk["twt"]) / 1e3,
        "twister_energy_MJ": max(s["E_wt"] for s in en["side"]) / 1e6,
        "shaft_speed_rpm": max(pk["w"]) * 60 / (2 * math.pi),
        "chopper_power_MW": pk["pchop"] / 1e6,
        "chopper_energy_MJ": en["E_chop"] / 1e6,
        "cable_tension_kN": max(pk["ten"]) / 1e3,
        "vbus_max_V": vbus_max,
        "payout_m": max(sum_payouts(plant)),
    }
    res.tasks = sched.report()
    res.fail_reasons = _check(m, d.limits)
    return res


def sum_payouts(plant):
    from .plant import side_geometry
    lp, ls, lp0, ls0 = side_geometry(plant.y[IX], plant.y0, plant.b)
    return lp - lp0, ls - ls0

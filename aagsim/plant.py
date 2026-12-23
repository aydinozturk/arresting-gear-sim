"""Iki milli fiziksel model — surekli zaman, SABIT adimli RK4.

Geometri (ust gorunum):
    iskele makarasi (0,+B) ---- halat ----\\
                                           kanca (x, y0)  -> ucak +x yonunde ilerler
    sancak makarasi (0,-B) ---- halat ----/

  l_port = sqrt(x^2 + (B - y0)^2),  l_stbd = sqrt(x^2 + (B + y0)^2)
  taraf bosaltimi   p_side = l_side - l_side(0)

VARSAYIMLAR (bilerek):
  * Kanca pandant uzerinde KAYMAZ: her tarafin kendi gerilimi var.
  * Ucak duz gider (y0 sabit). Yanal kuvvet hesaplanir ve raporlanir ama
    ucagin yanal hareketi modellenmez.
  * Her taraf: elastik halat + (agirliga gore cizelgeli) sok sonumleyici
    + tambur mili (su turbini, motor, mekanik fren ayni milde).

Durum vektoru: ortak 7 + taraf basina 12.
"""

import math

from .params import SIDES

# ortak durumlar
IX, IV, IVB0, IVB1, IECH, IETHR, IEROLL = range(7)
NCOMMON = 7
# taraf durumlari (ofset)
SD, W, Z, I, TH, TB, EWT, EMOT, ERL, EDMP, EFR, EBR = range(12)
NSIDE = 12
NSTATE = NCOMMON + 2 * NSIDE


def base(k):
    return NCOMMON + NSIDE * k


def side_geometry(x, y0, b):
    """(l_port, l_stbd, l0_port, l0_stbd)"""
    lp0 = b - y0
    ls0 = b + y0
    return math.sqrt(x * x + lp0 * lp0), math.sqrt(x * x + ls0 * ls0), lp0, ls0


class PlantInputs:
    __slots__ = ("i_cmd", "u_volt", "motor_on", "brake_cmd")

    def __init__(self):
        self.i_cmd = [0.0, 0.0]
        self.u_volt = [0.0, 0.0]
        self.motor_on = [True, True]
        self.brake_cmd = [0.0, 0.0]


class Plant:
    def __init__(self, d):
        self.d = d
        ac, cb = d.ac, d.cable
        self.b = d.deck.half_span
        self.m = ac.mass
        self.y0 = ac.offset
        if abs(self.y0) >= 0.9 * self.b:
            raise ValueError("kaciklik makara mesafesine cok yakin")
        m_est = ac.mass + d.faults.weight_est_error
        self.c_shock = cb.c_shock(m_est)
        self.k_shock = cb.k_shock_of(m_est)
        wb = d.sched.weight_bin(m_est)
        self.plate = [d.sched.plate_by_weight[wb]] * 2      # WTC on ayari
        temp = d.twister.t_ambient if d.twister_temp < 0 else d.twister_temp
        self.k_temp = 1.0 + d.twister.k_temp_coeff * (temp - d.twister.t_ambient)
        self.k_fault = [1.0, 1.0]
        self.brake_ok = [s != d.faults.brake_fail_side for s in SIDES]
        self.pcs_ok = True
        sh = d.pcs.shared
        self.c_bus = [d.pcs.c_bank, d.pcs.c_bank] if sh else [d.pcs.c_bank / 2] * 2
        self.r_chop = d.pcs.r_chop if sh else 2.0 * d.pcs.r_chop
        self.reset()

    def reset(self):
        d = self.d
        y = [0.0] * NSTATE
        y[IV] = d.ac.entry_speed
        y[IVB0] = d.pcs.v_nom
        y[IVB1] = d.pcs.v_nom
        self.y = y
        self.rep = {"tension": [0.0, 0.0], "hook": 0.0, "lateral": 0.0,
                    "t_wt": [0.0, 0.0], "t_mot": [0.0, 0.0], "t_brake": [0.0, 0.0],
                    "p_mot": [0.0, 0.0], "p_chop": 0.0, "thrust": d.ac.thrust}

    # ------------------------------------------------------------------
    def k_wt(self, k):
        return self.d.twister.k_max * self.plate[k] * self.k_temp * self.k_fault[k]

    def thrust(self, t):
        ac = self.d.ac
        if ac.thrust_cut_time >= 0.0 and t >= ac.thrust_cut_time:
            return ac.idle_thrust
        return ac.thrust

    def _tension(self, y, k, pay, paydot):
        cb = self.d.cable
        o = base(k)
        dd = pay - y[o + SD] - y[o + Z]
        rel = paydot - self.d.shaft.radius * y[o + W]
        cs = self.c_shock
        num = cb.k_cable * dd + cb.c_cable * rel + (cb.c_cable * self.k_shock / cs) * y[o + Z]
        t = num / (1.0 + cb.c_cable / cs)
        if t < 0.0:
            t = 0.0
        zdot = (t - self.k_shock * y[o + Z]) / cs
        return t, zdot, rel

    # ------------------------------------------------------------------
    def deriv(self, y, u, t_now):
        d = self.d
        ac, sh, mo, br, pc, cb = d.ac, d.shaft, d.motor, d.brake, d.pcs, d.cable
        dy = [0.0] * NSTATE
        x, v = y[IX], y[IV]
        lp, ls, lp0, ls0 = side_geometry(x, self.y0, self.b)
        ls_ = (lp, ls)
        l0_ = (lp0, ls0)
        lat_dir = (lp0, -ls0)          # yanal bilesen isaretli (B -/+ y0)

        f_hook = 0.0
        f_lat = 0.0
        p_bus = [0.0, 0.0]
        for k in (0, 1):
            o = base(k)
            l = ls_[k]
            pay = l - l0_[k]
            cx = x / l
            paydot = cx * v
            ten, zdot, rel = self._tension(y, k, pay, paydot)
            f_hook += ten * cx
            f_lat += ten * lat_dir[k] / l
            dy[o + Z] = zdot

            w = y[o + W]
            i = y[o + I]
            vb = max(50.0, y[IVB0] if (pc.shared or k == 0) else y[IVB1])
            emf = mo.kt * w
            on = u.motor_on[k] and self.pcs_ok
            if not on:
                dy[o + I] = -i / 2.0e-3
                v_app = 0.0
            elif d.ctrl.inner_mode == "bandwidth":
                wc = 2.0 * math.pi * d.ctrl.inner_bandwidth
                icmd = max(-mo.i_max, min(mo.i_max, u.i_cmd[k]))
                dy[o + I] = wc * (icmd - i)
                v_app = emf - (mo.l_ph * dy[o + I] + mo.r_ph * i)
                v_app = max(0.0, min(vb, v_app))
            else:
                v_app = max(0.0, min(vb, emf - u.u_volt[k]))
                dy[o + I] = (emf - v_app - mo.r_ph * i) / mo.l_ph

            ripple = 1.0
            if mo.ripple_amp != 0.0:
                ripple = 1.0 + mo.ripple_amp * math.sin(
                    mo.ripple_elec_mult * mo.pole_pairs * y[o + TH])
            t_mot = mo.kt * i * ripple
            t_wt = self.k_wt(k) * w * abs(w)
            t_fr = sh.friction * w
            tb = y[o + TB]
            t_br = tb * math.tanh(w / br.w_smooth) if tb > 0.0 else 0.0

            dy[o + TH] = w
            dy[o + SD] = sh.radius * w
            dy[o + W] = (ten * sh.radius - t_wt - t_mot - t_fr - t_br) / sh.inertia
            bcmd = max(0.0, min(br.t_max, u.brake_cmd[k])) if self.brake_ok[k] else 0.0
            dy[o + TB] = (bcmd - tb) / br.tau

            p_bus[k] = v_app * i if on else 0.0
            dy[o + EWT] = t_wt * w
            dy[o + EMOT] = emf * i * ripple if on else 0.0
            dy[o + ERL] = mo.r_ph * i * i if on else 0.0
            dy[o + EDMP] = cb.c_cable * (rel - zdot) ** 2 + self.c_shock * zdot * zdot
            dy[o + EFR] = t_fr * w
            dy[o + EBR] = t_br * w

            r = self.rep
            r["tension"][k] = ten
            r["t_wt"][k] = t_wt
            r["t_mot"][k] = t_mot
            r["t_brake"][k] = t_br
            r["p_mot"][k] = emf * i

        # --- ucak
        thr = self.thrust(t_now)
        f_roll = ac.roll_resist if v > 0.0 else 0.0
        dy[IX] = v
        dy[IV] = (thr - f_hook - f_roll) / self.m

        # --- DC bara(lar)
        p_chop_tot = 0.0
        buses = (0,) if pc.shared else (0, 1)
        for bi in buses:
            idx = IVB0 if bi == 0 else IVB1
            vb = max(50.0, y[idx])
            p_in = (p_bus[0] + p_bus[1]) if pc.shared else p_bus[bi]
            p_chop = (vb - pc.v_chop) * vb / self.r_chop if vb > pc.v_chop else 0.0
            p_chop_tot += p_chop
            dy[idx] = (p_in - p_chop) / (self.c_bus[bi] * vb)
        if pc.shared:
            dy[IVB1] = dy[IVB0]
        dy[IECH] = p_chop_tot
        dy[IETHR] = thr * v
        dy[IEROLL] = f_roll * v

        self.rep["hook"] = f_hook
        self.rep["lateral"] = f_lat
        self.rep["p_chop"] = p_chop_tot
        self.rep["thrust"] = thr
        return dy

    # ------------------------------------------------------------------
    def step(self, dt, u, t_now):
        y = self.y
        k1 = self.deriv(y, u, t_now)
        y2 = [y[j] + 0.5 * dt * k1[j] for j in range(NSTATE)]
        k2 = self.deriv(y2, u, t_now + 0.5 * dt)
        y3 = [y[j] + 0.5 * dt * k2[j] for j in range(NSTATE)]
        k3 = self.deriv(y3, u, t_now + 0.5 * dt)
        y4 = [y[j] + dt * k3[j] for j in range(NSTATE)]
        k4 = self.deriv(y4, u, t_now + dt)
        s6 = dt / 6.0
        for j in range(NSTATE):
            y[j] += s6 * (k1[j] + 2.0 * k2[j] + 2.0 * k3[j] + k4[j])
        im = self.d.motor.i_max
        for k in (0, 1):
            o = base(k)
            y[o + I] = max(-im, min(im, y[o + I]))
        y[IVB0] = max(50.0, y[IVB0])
        y[IVB1] = max(50.0, y[IVB1])
        self.deriv(y, u, t_now + dt)

    # ------------------------------------------------------------------
    def energy(self):
        d = self.d
        y = self.y
        ke0 = 0.5 * self.m * d.ac.entry_speed ** 2
        ke = 0.5 * self.m * y[IV] ** 2
        lp, ls, lp0, ls0 = side_geometry(y[IX], self.y0, self.b)
        pays = (lp - lp0, ls - ls0)
        rot = spring = 0.0
        e = {k: 0.0 for k in ("E_wt", "E_mot", "E_rloss", "E_damp", "E_fric", "E_brake")}
        per_side = []
        mag = 0.0
        for k in (0, 1):
            o = base(k)
            rot += 0.5 * d.shaft.inertia * y[o + W] ** 2
            dd = pays[k] - y[o + SD] - y[o + Z]
            spring += 0.5 * d.cable.k_cable * max(0.0, dd) ** 2 + 0.5 * self.k_shock * y[o + Z] ** 2
            mag += 0.5 * d.motor.l_ph * y[o + I] ** 2
            s = {"E_wt": y[o + EWT], "E_mot": y[o + EMOT], "E_rloss": y[o + ERL],
                 "E_damp": y[o + EDMP], "E_fric": y[o + EFR], "E_brake": y[o + EBR]}
            per_side.append(s)
            for kk in e:
                e[kk] += s[kk]
        cap0 = sum(0.5 * c * d.pcs.v_nom ** 2 for c in (self.c_bus if not d.pcs.shared else self.c_bus[:1]))
        if d.pcs.shared:
            cap = 0.5 * self.c_bus[0] * y[IVB0] ** 2
        else:
            cap = 0.5 * self.c_bus[0] * y[IVB0] ** 2 + 0.5 * self.c_bus[1] * y[IVB1] ** 2
        out = {"ke0": ke0, "ke": ke, "rot": rot, "spring": spring,
               "E_thrust": y[IETHR], "E_roll": y[IEROLL], "E_chop": y[IECH],
               "cap_delta": cap - cap0, "magnetic": mag, "side": per_side}
        out.update(e)
        return out

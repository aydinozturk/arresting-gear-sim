"""Kontrol katmani — gercek AAG'nin yazilim birimlerine karsilik gelen gorevler.

  supervisor  100 Hz  ariza tanima, mod                      (SCS/HMAP'in yerel parcasi)
  trajectory  500 Hz  hiz referansi v_ref(x)                 (ESL: yorunge ureteci)
  aec        1000 Hz  iki mil icin tork komutu + yonlendirme  (AEC)
  bsc        1000 Hz  fren servo; AEC kalp atisi kaybolursa   (BSC — sicak yedek)
                      tum yasayi kendisi kosar
  inner     10000 Hz  akim kontrolu (yalnizca "detailed")    (inverter)

Su turbini plakasi (WTC) angajmandan ONCE ucak ayar dosyasindaki agirliga gore
konumlanir; arrest boyunca sabittir.

Kestirim (gercek AAG'de oldugu gibi yalnizca enkoderler):
  * kaciklik y0: iki tambur bosaltimindan kapali formda (ESL anlik goruntu fikri)
      y0 = ((s_p + B)^2 - (s_s + B)^2) / (2 (s_p + s_s))
  * konum x: l_taraf = s_taraf + l0_taraf  ->  x = sqrt(l^2 - l0^2)
  * hiz v: v = r * w * l / x  (iki tarafin ortalamasi)
  * temas hizi v0: x >= x_engage aninda kestirilen hiz (anlik goruntu)
Halat esnemesi yuzunden tambur hep biraz geride kalir: kestirim sistematik
olarak gecikir. Bu bilerek telafi edilmedi; "oracle" kestirimci ile fark olculur.
"""

import math

STATE_KEYS = ("integ", "prev_w", "wdot_f", "delta", "prev_delta", "ddelta_f",
              "prev_x", "xdot_f", "work", "final", "z_hat", "snap", "v0_est", "y0_est", "y0_latched",
              "runout_target", "kp", "ki", "sbin", "integ_i", "pcs_down",
              "motor_down", "twister_down", "bsc_active", "bsc_t0", "mode")


def ref_profile(x, v0, xf, x_eng, x_ramp):
    """Yavaslama x_eng..x_ramp arasinda rampalanir, sonra sabit (eski modelle ayni)."""
    a_nom = v0 * v0 / (2.0 * max(1.0, xf - 0.5 * (x_eng + x_ramp)))
    if x < x_eng:
        return v0, 0.0
    if x < x_ramp:
        f = (x - x_eng) / (x_ramp - x_eng)
        v2 = v0 * v0 - a_nom * (x - x_eng) ** 2 / (x_ramp - x_eng)
        return math.sqrt(max(0.0, v2)), a_nom * f
    v2 = v0 * v0 - a_nom * (x_ramp - x_eng) - 2.0 * a_nom * (x - x_ramp)
    return math.sqrt(max(0.0, v2)), a_nom


def offset_from_payouts(sp, ss, b):
    s = sp + ss
    if s <= 1e-6:
        return 0.0
    return ((sp + b) ** 2 - (ss + b) ** 2) / (2.0 * s)


class Controller:
    def __init__(self, d, sensors):
        self.d = d
        self.sn = sensors
        c, mo = d.ctrl, d.motor
        wc = 2.0 * math.pi * c.inner_bandwidth
        self.kp_i = mo.l_ph * wc
        self.ki_i = mo.r_ph * wc
        self.m_est = d.ac.mass + d.faults.weight_est_error
        self.wbin = d.sched.weight_bin(self.m_est)
        self.plate = d.sched.plate_by_weight[self.wbin]
        self.alpha = d.sched.assist_by_weight[self.wbin]
        self.b = d.deck.half_span
        # gorev ic durumu
        self.integ = 0.0
        self.prev_w = (0.0, 0.0)
        self.wdot_f = (0.0, 0.0)
        self.delta = (0.0, 0.0)        # kestirilen halat + sonumleyici esnemesi [m]
        self.prev_delta = (0.0, 0.0)
        self.ddelta_f = (0.0, 0.0)
        cb = d.cable
        self.k_c = cb.k_cable
        self.k_sh = cb.k_shock_of(self.m_est)
        self.c_sh = cb.c_shock(self.m_est)
        self.z_hat = (0.0, 0.0)        # sok sonumleyici deformasyonu gozlemcisi [m]
        self.snap = False
        self.final = False             # kesin v0 kestirimi yapildi mi
        self.prev_x = 0.0
        self.xdot_f = 0.0
        self.work = 0.0                # kancanin ucaga yaptigi (kestirilen) is [J]
        self.buf = []                  # (t, x_est, is) — kesin v0 icin pencere
        self.v0_est = 0.0
        self.y0_est = 0.0
        self.y0_latched = False
        self.runout_target = d.sched.runout_by_speed[-1]
        self.kp = self.ki = 0.0
        self.sbin = -1
        self.integ_i = (0.0, 0.0)
        self.pcs_down = False
        self.motor_down = (False, False)
        self.twister_down = (False, False)   # turbin su basinci sensoruyle tanima
        self.bsc_active = False
        self.bsc_t0 = -1.0
        self.mode = "READY"
        # aktuator ciktilari
        self.v_ref = d.ac.entry_speed
        self.i_cmd = (0.0, 0.0)
        self.brake_cmd = (0.0, 0.0)
        self.t_cmd = (0.0, 0.0)
        self.u_volt = (0.0, 0.0)
        self.aec_last_out = 0.0
        self.links = None          # sim tarafindan baglanir

    # ------------------------------------------------------------ kestirim
    def estimate(self):
        if self.d.ctrl.estimator == "oracle":
            x, v, y0 = self.sn.truth()
            return x, v, y0
        b = self.b
        sp = self.sn.drum_payout(0) + self.delta[0]
        ss = self.sn.drum_payout(1) + self.delta[1]
        y0 = self.y0_est if self.y0_latched else 0.0
        l0 = (b - y0, b + y0)
        xs = []
        ls = []
        for k, s in enumerate((sp, ss)):
            l = max(l0[k], s + l0[k])
            ls.append(l)
            xs.append(math.sqrt(max(0.0, l * l - l0[k] * l0[k])))
        x = 0.5 * (xs[0] + xs[1])
        r = self.d.shaft.radius
        xx = max(x, 0.5)
        v = 0.5 * sum(r * self.sn.omega(k) * ls[k] / xx for k in (0, 1))
        return x, v, y0

    def _offset_snapshot(self, state):
        if self.y0_latched or self.d.ctrl.estimator == "oracle":
            return
        sp = self.sn.drum_payout(0) + self.delta[0]
        ss = self.sn.drum_payout(1) + self.delta[1]
        if sp + ss >= self.d.ctrl.s_offset_snap:
            y0 = offset_from_payouts(sp, ss, self.b)
            y0 = max(-0.8 * self.b, min(0.8 * self.b, y0))
            state["y0_est"] = y0
            state["y0_latched"] = True
            self.y0_est, self.y0_latched = y0, True

    def _v0_from_window(self):
        """Telafili konumun penceredeki egimi (pencere ortasinda) + o ana kadar
        kancanin yaptigi isin geri hesabi:  v0^2 = v^2 + 2W/m."""
        n = len(self.buf)
        tm = sum(p[0] for p in self.buf) / n
        xm = sum(p[1] for p in self.buf) / n
        sxx = sum((p[0] - tm) ** 2 for p in self.buf)
        slope = sum((p[0] - tm) * (p[1] - xm) for p in self.buf) / max(sxx, 1e-12)
        w_mid = self.buf[n // 2][2]
        return math.sqrt(max(0.0, slope * slope + 2.0 * w_mid / self.m_est))

    def k_est(self, k):
        kk = self.d.twister.k_max * self.plate
        return kk * self.d.faults.twister_fail_frac if self.twister_down[k] else kk

    # ------------------------------------------------------------ gorevler
    def task_supervisor(self, t):
        d, f = self.d, self.d.faults
        dl = d.ctrl.fault_detect_delay
        st = {}
        st["pcs_down"] = 0.0 <= f.pcs_loss_time and t >= f.pcs_loss_time + dl
        md = [False, False]
        if f.motor_fail_time >= 0.0 and t >= f.motor_fail_time + dl:
            md[0 if f.motor_fail_side == "port" else 1] = True
        st["motor_down"] = tuple(md)
        td = [False, False]
        if d.ctrl.twister_detect and f.twister_fail_time >= 0.0 and t >= f.twister_fail_time + dl:
            td[0 if f.twister_fail_side == "port" else 1] = True
        st["twister_down"] = tuple(td)
        if not self.bsc_active and t - self.aec_last_out > d.ctrl.bsc_takeover_delay \
                and t > 0.05:
            st["bsc_active"] = True
            st["bsc_t0"] = t
        return st, {}

    def task_trajectory(self, t):
        c = self.d.ctrl
        x, v, _ = self.estimate()
        if not self.snap:
            return {}, {"v_ref": v}
        vr, _ = ref_profile(x, self.v0_est, self.runout_target, c.x_engage, c.x_ramp)
        return {}, {"v_ref": vr}

    def _law(self, t):
        """AEC yasasi. BSC devraldiginda ayni yasayi BSC kosar (sicak yedek)."""
        d, c, sh, mo = self.d, self.d.ctrl, self.d.shaft, self.d.motor
        st = {}
        dt = c.tasks["aec"].period
        w = (self.sn.omega(0), self.sn.omega(1))
        a = dt / (c.wdot_tau + dt)
        wdot_f = tuple(self.wdot_f[k] + a * ((w[k] - self.prev_w[k]) / dt - self.wdot_f[k])
                       for k in (0, 1))
        st["prev_w"] = w
        st["wdot_f"] = wdot_f
        if c.stretch_comp and c.estimator == "encoder":
            # halat gerilimi kestirimi: T*r = J*dw + T_turbin + T_motor + T_surt + T_fren
            dl = []
            ten_est = []
            zh = []
            for k in (0, 1):
                t_mot = mo.kt * self.sn.current(k)
                tq = (sh.inertia * wdot_f[k] + self.k_est(k) * w[k] * abs(w[k]) + t_mot
                      + sh.friction * w[k] + self.sn.brake_torque(k))
                tk = max(0.0, tq / sh.radius)
                ten_est.append(tk)
                # seri yay-sonumleyici gozlemcisi: z' = (T - k_sa z) / c_sa
                z = self.z_hat[k] + dt * (tk - self.k_sh * self.z_hat[k]) / self.c_sh
                zh.append(z)
                dl.append(tk / self.k_c + z)
            self._ten_est = ten_est
            st["z_hat"] = tuple(zh)
            self.z_hat = tuple(zh)
            dd = tuple(self.ddelta_f[k] + a * ((dl[k] - self.prev_delta[k]) / dt - self.ddelta_f[k])
                       for k in (0, 1))
            st["delta"] = tuple(dl)
            st["prev_delta"] = tuple(dl)
            st["ddelta_f"] = dd
            self.delta, self.ddelta_f = tuple(dl), dd
        self._offset_snapshot(st)
        x, v, y0 = self.estimate()
        ax = dt / (c.xdot_tau + dt)
        xdot_f = self.xdot_f + ax * ((x - self.prev_x) / dt - self.xdot_f)
        st["prev_x"], st["xdot_f"] = x, xdot_f
        if not self.final and c.estimator == "encoder" and c.stretch_comp:
            b = self.b
            f_hook = 0.0
            for k, l0 in enumerate((b - y0, b + y0)):
                l = math.sqrt(x * x + l0 * l0)
                f_hook += self._ten_est[k] * x / max(l, 1e-6)
            st["work"] = self.work + (f_hook - c.thrust_assumed) * max(0.0, x - self.prev_x)
            self.work = st["work"]
            self.buf.append((t, x, self.work))
            if len(self.buf) > c.snap_window:
                del self.buf[0]

        v0_new = None
        two_stage = c.estimator == "encoder" and c.stretch_comp
        if not two_stage and not self.snap and x >= c.x_engage:
            v0_new = v                              # tek asama: anlik tambur hizi
            st.update(snap=True, final=True, mode="ARREST")
            self.snap = self.final = True
        elif two_stage and not self.snap and x >= c.x_engage and len(self.buf) >= 10:
            v0_new = self._v0_from_window()         # gecici (kontrol baslasin)
            st.update(snap=True, mode="ARREST")
            self.snap = True
        elif two_stage and self.snap and not self.final and x >= c.x_snap:
            v0_new = self._v0_from_window()         # kesin
            st["final"] = True
            self.final = True
        if v0_new is not None:
            sb = d.sched.speed_bin(v0_new)
            st.update(v0_est=v0_new, sbin=sb, runout_target=d.sched.runout_for(v0_new, sb),
                      kp=d.sched.kp[self.wbin][sb], ki=d.sched.ki[self.wbin][sb])
            self.v0_est, self.sbin = v0_new, sb
            self.runout_target = st["runout_target"]
            self.kp, self.ki = st["kp"], st["ki"]

        tq = [0.0, 0.0]
        sat = False
        if self.snap:
            _, a_ref = ref_profile(x, self.v0_est, self.runout_target, c.x_engage, c.x_ramp)
            f_req = self.m_est * a_ref + c.thrust_assumed
            b = self.b
            l0 = (b - y0, b + y0)
            l = [math.sqrt(x * x + l0[k] * l0[k]) for k in (0, 1)]
            cx = [x / l[k] for k in (0, 1)]
            cy = [l0[k] / l[k] for k in (0, 1)]
            if c.lateral == "null":
                den = max(c.dsdx_floor * 0.5, cx[0] * cy[1] + cx[1] * cy[0])
                ten = [f_req * cy[1] / den, f_req * cy[0] / den]
            else:
                ten = [f_req / max(c.dsdx_floor, cx[0] + cx[1])] * 2
            e = v - self.v_ref
            fb = self.kp * e + self.ki * self.integ
            a_nom = self.v0_est ** 2 / (2.0 * max(1.0, self.runout_target
                                                   - 0.5 * (c.x_engage + c.x_ramp)))
            f_cap = self.m_est * c.decel_cap * a_nom + c.thrust_assumed
            for k in (0, 1):
                t_wt = self.k_est(k) * w[k] * abs(w[k])
                tq[k] = ten[k] * sh.radius - t_wt + fb
                cap_k = ten[k] * (f_cap / max(f_req, 1.0)) * sh.radius - t_wt
                tq[k] = min(tq[k], cap_k)
            cap_hi = mo.t_max + (d.brake.t_max if c.brake_routing else 0.0)
            sat = any(tq[k] > cap_hi or tq[k] < -mo.t_max for k in (0, 1))
            integ = self.integ
            if x >= c.x_ramp and (not sat or (e < 0.0 and tq[0] > 0) or (e > 0.0 and tq[0] < 0)):
                integ = max(-c.integ_clamp, min(c.integ_clamp, self.integ + e * dt))
            st["integ"] = integ
        if self.alpha > 0.0 and x < c.assist_until:
            for k in (0, 1):
                if wdot_f[k] > 0.0:
                    tq[k] -= self.alpha * sh.inertia * wdot_f[k]

        # --- tork yonlendirme (ESL: motor once, asan kisim / ariza -> fren)
        i_cmd = [0.0, 0.0]
        brk = [0.0, 0.0]
        for k in (0, 1):
            avail = not (self.pcs_down or self.motor_down[k])
            if avail:
                tm = max(-mo.t_max, min(mo.t_max, tq[k]))
                rest = tq[k] - tm
                if c.brake_routing:
                    brk[k] = max(0.0, rest)
            else:
                tm = 0.0
                brk[k] = max(0.0, tq[k])
            i_cmd[k] = tm / mo.kt
        return st, {"i_cmd": tuple(i_cmd), "brake_cmd": tuple(brk), "t_cmd": tuple(tq)}

    def task_aec(self, t):
        st, out = self._law(t)
        out["_aec"] = True
        return st, out

    def task_bsc(self, t):
        if not self.bsc_active:
            return {}, {}
        return self._law(t)

    def task_inner(self, t):
        mo = self.d.motor
        dt = self.d.ctrl.tasks["inner"].period
        icmd = self.links["inverter"].recv(t, (0.0, 0.0))
        us, ints = [], []
        for k in (0, 1):
            i = self.sn.current(k)
            emf = mo.kt * self.sn.omega(k)
            ic = max(-mo.i_max, min(mo.i_max, icmd[k]))
            e = ic - i
            raw = self.kp_i * e + self.ki_i * self.integ_i[k]
            vb = self.sn.vbus(k)
            u = max(emf - vb, min(emf, raw))
            integ = self.integ_i[k]
            if abs(raw - u) < 1e-9 or (raw - u) * e < 0.0:
                integ += e * dt
            us.append(u)
            ints.append(integ)
        return {"integ_i": tuple(ints)}, {"u_volt": tuple(us)}

    # ------------------------------------------------------------ uygulama
    def apply_state(self, st):
        for k, v in st.items():
            setattr(self, k, v)

    def apply_output(self, out, t):
        if out.pop("_aec", False):
            self.aec_last_out = t
        for k, v in out.items():
            setattr(self, k, v)
            if k == "i_cmd":
                self.links["inverter"].send(t, v)
            elif k == "brake_cmd":
                self.links["brake"].send(t, v)

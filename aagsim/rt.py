"""Gercek zamanli gorev ve baglanti katmani (eski `aag.rt`'nin genellestirilmis hali).

Her gorev kendi periyodunda serbest birakilir, girisini serbest birakma aninda
okur, ciktisini `release + yurutme_suresi` aninda uygular. Overrun politikasi
"skip" (onceki is bitmeden gelen serbest birakma atlanir) veya "queue".

Olcum yolu: GUVERTE AGI YOK. Gercek AAG'de oldugu gibi kontrolcu tambur
enkoderlerini ve motor akimlarini yerel olarak okur.
"""

import math

from .plant import base, TH, TB, W, I, IVB0, IVB1, IX, IV


class DelayLink:
    __slots__ = ("spec", "rng", "q", "last", "drops", "sent")

    def __init__(self, spec, rng):
        self.spec = spec
        self.rng = rng
        self.q = []
        self.last = None
        self.drops = 0
        self.sent = 0

    def send(self, t, value):
        s = self.spec
        self.sent += 1
        if s.dropout > 0.0 and self.rng.random() < s.dropout:
            self.drops += 1
            return
        lat = s.latency
        if s.jitter > 0.0:
            lat += self.rng.uniform(-s.jitter, s.jitter)
        if s.latency <= 0.0 and s.jitter <= 0.0:
            self.last = (t, value)
            return
        self.q.append((t + max(0.0, lat), t, value))

    def recv(self, t, default):
        if self.q:
            keep = []
            for a, st, v in self.q:
                if a <= t + 1e-12:
                    if self.last is None or st >= self.last[0]:
                        self.last = (st, v)
                else:
                    keep.append((a, st, v))
            self.q = keep
        return default if self.last is None else self.last[1]


class Sensors:
    """Kontrolcunun gordugu olcumler (yerel)."""

    def __init__(self, plant, d):
        self.plant = plant
        self.d = d
        n = d.ctrl.encoder_counts
        self.q_angle = (2.0 * math.pi / n) if n > 0 else 0.0

    def _q(self, a):
        q = self.q_angle
        return a if q <= 0.0 else q * math.floor(a / q)

    def drum_payout(self, k):
        return self.d.shaft.radius * self._q(self.plant.y[base(k) + TH])

    def omega(self, k):
        return self.plant.y[base(k) + W]

    def current(self, k):
        return self.plant.y[base(k) + I]

    def brake_torque(self, k):
        """Fren basinc sensoru (HCUIB geri beslemesi) -> fren torku."""
        tb = self.plant.y[base(k) + TB]
        return tb * math.tanh(self.plant.y[base(k) + W] / self.d.brake.w_smooth) if tb > 0 else 0.0

    def vbus(self, k):
        return self.plant.y[IVB0 if (self.d.pcs.shared or k == 0) else IVB1]

    # yalnizca "oracle" kestirimci ve metrikler icin
    def truth(self):
        y = self.plant.y
        return y[IX], y[IV], self.plant.y0


class Task:
    __slots__ = ("spec", "fn", "rng", "next_release", "pending", "prev_finish",
                 "misses", "releases", "max_latency", "sum_latency", "skipped", "alive")

    def __init__(self, spec, fn, rng):
        self.spec = spec
        self.fn = fn
        self.rng = rng
        self.next_release = 0.0
        self.pending = []
        self.prev_finish = 0.0
        self.misses = 0
        self.releases = 0
        self.max_latency = 0.0
        self.sum_latency = 0.0
        self.skipped = 0
        self.alive = True

    def exec_time(self):
        s = self.spec
        e = s.exec_mean
        if s.exec_jitter > 0.0:
            e += self.rng.uniform(-s.exec_jitter, s.exec_jitter)
        if s.overrun_prob > 0.0 and self.rng.random() < s.overrun_prob:
            e *= s.overrun_factor
        return max(0.0, e)


class Scheduler:
    def __init__(self, d, tasks, apply_state, apply_output):
        self.skip = d.ctrl.overrun_policy == "skip"
        self.tasks = tasks
        self.apply_state = apply_state
        self.apply_output = apply_output

    def task(self, name):
        for tk in self.tasks:
            if tk.spec.name == name:
                return tk
        return None

    def step(self, t):
        for tk in self.tasks:
            if tk.pending:
                still = []
                for at, out in tk.pending:
                    if at <= t + 1e-12:
                        self.apply_output(out, at)
                    else:
                        still.append((at, out))
                tk.pending = still
        for tk in self.tasks:
            while t + 1e-12 >= tk.next_release:
                rel = tk.next_release
                tk.next_release += tk.spec.period
                if not tk.alive:
                    continue
                if self.skip and tk.prev_finish > rel + 1e-12:
                    tk.skipped += 1
                    tk.misses += 1
                    continue
                state, out = tk.fn(rel)
                if state:
                    self.apply_state(state)
                dur = tk.exec_time()
                start = rel if rel > tk.prev_finish else tk.prev_finish
                finish = start + dur
                tk.prev_finish = finish
                lat = finish - rel
                if lat > tk.spec.period:
                    tk.misses += 1
                tk.releases += 1
                tk.sum_latency += lat
                tk.max_latency = max(tk.max_latency, lat)
                if out:
                    tk.pending.append((finish, out))

    def report(self):
        return {tk.spec.name: {
            "releases": tk.releases,
            "deadline_misses": tk.misses,
            "skipped": tk.skipped,
            "max_latency_us": tk.max_latency * 1e6,
            "mean_latency_us": (tk.sum_latency / tk.releases * 1e6) if tk.releases else 0.0,
        } for tk in self.tasks}

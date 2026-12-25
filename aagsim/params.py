"""aagsim tasarim parametreleri.

!!! UYARI !!!
Buradaki TUM sayisal degerler VARSAYIMDIR. Varsayilanlar, eski `aag` paketinin
tek tamburlu modelinin iki mile (iskele + sancak) bolunmus esdegeridir
(bkz. `legacy_equivalent_note`). Kendi tasariminizi `designs/*.json` dosyasinda
tutun ve `python3 -m aagsim --design dosya.json ...` ile kosun.

Isaret kurali: yanal kacikilik y0 > 0  => kanca ISKELE (port) tarafina yakin.
Iskele makarasi (0, +B), sancak makarasi (0, -B) noktasindadir.
"""

import json
from dataclasses import dataclass, field, fields, asdict, is_dataclass, replace
from typing import List, Optional

SIDES = ("port", "stbd")

legacy_equivalent_note = """
Eski tek tambur (J, k_wt, kt, R, L, f, k_cable...) ile iki milli model arasindaki
esdegerlik (simetrik angajman, y0 = 0):
  her mil kablo hizinin YARISINI tasir, ayni yaricapta ayni bosaltim:
    J_mil = 2 J,  k_mil = 4 k_wt,  f_mil = 2 f,  kt_mil = 2 kt,
    R_mil = 2 R,  L_mil = 2 L,  i_max_mil = i_max / 2,  t_max_mil = t_max,
    k_kablo_taraf = 2 k_cable, c_kablo_taraf = 2 c_cable, sok sonumleyici x2.
Bu esdegerlik tests/test_aagsim.py icinde eski plant'la karsilastirilarak
dogrulanir.
"""


# --------------------------------------------------------------------------
@dataclass
class Aircraft:
    mass: float = 22000.0           # VARSAYIM: kanca agirligi [kg]
    entry_speed: float = 65.0       # VARSAYIM: temas hizi [m/s]
    offset: float = 0.0             # yanal kaciklik y0 [m], + = iskele
    thrust: float = 100.0e3         # VARSAYIM: tam gaz itki [N]
    thrust_cut_time: float = -1.0   # <0: arrest boyunca tam gaz; >=0: bu anda rolantiye
    idle_thrust: float = 10.0e3     # VARSAYIM: rolanti itkisi [N]
    roll_resist: float = 6.0e3      # VARSAYIM [N]


@dataclass
class Deck:
    half_span: float = 15.0         # VARSAYIM: makara yanal mesafesi B [m]


@dataclass
class Cable:
    """TARAF BASINA halat + sok sonumleyici."""
    k_cable: float = 8.0e5          # VARSAYIM [N/m]
    c_cable: float = 2.0e4          # VARSAYIM [N.s/m]
    k_shock: float = 6.0e5          # VARSAYIM [N/m]  (referans agirlikta)
    c_shock_ref: float = 1.2e5      # VARSAYIM [N.s/m]
    w_ref: float = 18000.0          # VARSAYIM [kg]
    shock_exp: float = 1.0
    shock_k_exp: float = 1.0
    scheduling: str = "scheduled"   # "scheduled" | "fixed"

    def c_shock(self, mass):
        if self.scheduling == "fixed":
            return self.c_shock_ref
        return self.c_shock_ref * (mass / self.w_ref) ** self.shock_exp

    def k_shock_of(self, mass):
        if self.scheduling == "fixed":
            return self.k_shock
        return self.k_shock * (mass / self.w_ref) ** self.shock_k_exp


@dataclass
class Shaft:
    """TARAF BASINA tambur mili."""
    radius: float = 0.55            # VARSAYIM [m]
    inertia: float = 600.0          # VARSAYIM [kg.m^2]  (tambur + motor + turbin rotoru)
    friction: float = 240.0         # VARSAYIM [N.m.s/rad]


@dataclass
class Twister:
    """TARAF BASINA su turbini. T = k_max * plaka * k_sicaklik * w|w|."""
    k_max: float = 23.6             # VARSAYIM: plaka tam kapali (azami tork) katsayi
    plate_min: float = 0.25         # en acik plaka (en dusuk tork) orani
    plate_rate: float = 0.10        # plaka servo hizi [oran/s]
    water_mass: float = 1500.0      # VARSAYIM: turbin + devre su kutlesi [kg]
    cp: float = 4186.0              # [J/kg.K]
    t_ambient: float = 30.0         # [C]
    t_max: float = 90.0             # VARSAYIM: izin verilen azami su sicakligi [C]
    k_temp_coeff: float = -0.002    # VARSAYIM: k'nin sicaklikla degisimi [1/K]
    cooling_tau: float = 600.0      # VARSAYIM: soguma zaman sabiti [s]


@dataclass
class Motor:
    """TARAF BASINA endüksiyon motoru + inverter (toplulastirilmis)."""
    kt: float = 60.0                # VARSAYIM [N.m/A] (= ke)
    r_ph: float = 0.008             # VARSAYIM [ohm]
    l_ph: float = 0.8e-3            # VARSAYIM [H]
    i_max: float = 3750.0           # VARSAYIM: inverter akim limiti [A]
    t_max: float = 220.0e3          # VARSAYIM: tork limiti [N.m]
    ripple_amp: float = 0.0         # negatif dizi kaynakli tork dalgalanmasi (tepe oran)
    ripple_elec_mult: float = 2.0   # dalgalanma frekansi = mult * elektriksel frekans
    pole_pairs: int = 4             # VARSAYIM


@dataclass
class Brake:
    """TARAF BASINA hidrolik disk fren (BSC yolu)."""
    t_max: float = 250.0e3          # VARSAYIM [N.m]
    tau: float = 0.06               # VARSAYIM: hidrolik gecikme [s]
    w_smooth: float = 0.5           # sifir hiz civarinda yumusatma [rad/s]


@dataclass
class PCS:
    shared: bool = True             # iki motor ayni DC barayi paylasir mi
    v_nom: float = 6500.0           # VARSAYIM [V]
    v_max: float = 7500.0
    v_chop: float = 7000.0          # enerji bosaltma (ED) esigi [V]
    r_chop: float = 0.05            # ED direnci [ohm] (paylasimli bara icin)
    c_bank: float = 1.5             # ESCB [F] (paylasimli bara icin)


# --------------------------------------------------------------------------
def _grid(f):
    return [[f(i, j) for j in range(4)] for i in range(4)]


@dataclass
class Schedule:
    """Ucak sinifina gore cizelgeler. Satir = agirlik bin'i, sutun = hiz bin'i.

    Agirlik ucak ayar dosyasindan (operatorun sectigi tip) gelir; hiz, angajman
    aninda mil hareketinden KESTIRILIR (anlik goruntu).
    """
    weight_edges: List[float] = field(default_factory=lambda: [14000.0, 18000.0, 22000.0])
    speed_edges: List[float] = field(default_factory=lambda: [56.0, 64.0, 72.0])
    runout_by_speed: List[float] = field(default_factory=lambda: [66.0, 82.0, 97.0, 101.0])
    # "bins": hedef kacis hiz sinifi icinde sabit (sinir uzerinde basamak).
    # "interp": sinif merkezleri arasinda dogrusal; hiz kestirimindeki kucuk bir hata
    # hedefi de kucuk degistirir. bkz. docs/tasarim-simulatoru.md "Hiz siniri ucurumu".
    runout_mode: str = "bins"
    kp: List[List[float]] = field(default_factory=lambda: _grid(
        lambda i, j: 6.0e3 + 4.0e3 * i + 1.5e3 * j))
    ki: List[List[float]] = field(default_factory=lambda: _grid(
        lambda i, j: 9.0e3 + 6.0e3 * i + 2.0e3 * j))
    # su turbini plakasi — WTC angajmandan ONCE agirlik bin'ine gore konumlar
    plate_by_weight: List[float] = field(default_factory=lambda: [0.40, 0.60, 1.0, 1.0])
    # angajman destegi (ataletsel kompanzasyon) — GA US2006/0131462 [0027]
    assist_by_weight: List[float] = field(default_factory=lambda: [0.9, 0.7, 0.5, 0.0])

    def weight_bin(self, mass):
        return sum(1 for e in self.weight_edges if mass > e)

    def speed_bin(self, speed):
        return sum(1 for e in self.speed_edges if speed > e)

    def runout_for(self, speed, sb):
        """Kestirilen hiz icin hedef kacis."""
        r = self.runout_by_speed
        if self.runout_mode != "interp" or len(r) < 2:
            return r[sb]
        c = speed_centers(self.speed_edges)
        if speed <= c[0]:
            return r[0]
        for i in range(1, len(c)):
            if speed <= c[i]:
                return r[i - 1] + (r[i] - r[i - 1]) * (speed - c[i - 1]) / (c[i] - c[i - 1])
        return r[-1]


def speed_centers(e):
    """Hiz siniflarinin merkezleri; uc siniflar komsu sinif genisliginin yarisi kadar disarida."""
    w0 = (e[1] - e[0]) if len(e) >= 2 else 8.0
    w1 = (e[-1] - e[-2]) if len(e) >= 2 else 8.0
    return [e[0] - w0 / 2.0] + [(e[i - 1] + e[i]) / 2.0 for i in range(1, len(e))] + [e[-1] + w1 / 2.0]


@dataclass
class TaskSpec:
    name: str = ""
    period: float = 1e-3
    exec_mean: float = 0.0
    exec_jitter: float = 0.0
    overrun_prob: float = 0.0
    overrun_factor: float = 3.0


@dataclass
class LinkSpec:
    name: str = ""
    latency: float = 0.0
    jitter: float = 0.0
    dropout: float = 0.0


def _tasks():
    return {
        "supervisor": TaskSpec("supervisor", 1.0 / 100.0, 120e-6, 20e-6),
        "trajectory": TaskSpec("trajectory", 1.0 / 500.0, 80e-6, 15e-6),
        "aec": TaskSpec("aec", 1.0 / 1000.0, 150e-6, 30e-6),
        "bsc": TaskSpec("bsc", 1.0 / 1000.0, 100e-6, 20e-6),
        "inner": TaskSpec("inner", 1.0 / 10000.0, 25e-6, 5e-6),
    }


def _links():
    return {
        # AEC -> inverterler (akim komutu), AEC -> BSC (fren komutu)
        "inverter": LinkSpec("inverter", latency=0.0),
        "brake": LinkSpec("brake", latency=0.0),
    }


@dataclass
class Control:
    base_dt: float = 2.0e-4             # taban adim [s]; "detailed" icin 5e-5 kullanin
    inner_mode: str = "bandwidth"       # "bandwidth" (ideal akim cevrimi) | "detailed"
    inner_bandwidth: float = 400.0      # [Hz]
    overrun_policy: str = "skip"        # "skip" | "queue"
    estimator: str = "encoder"          # "encoder" (gercekci) | "oracle" (karsilastirma)
    encoder_counts: int = 0             # devir basina sayim; 0 = ideal
    x_engage: float = 6.0               # anlik goruntu + arrest fazina gecis [m]
    x_ramp: float = 28.0                # yavaslamanin tam degere ciktigi travel [m]
    s_offset_snap: float = 1.5          # kaciklik kestirimi icin min toplam bosaltim [m]
    x_snap: float = 18.0                # temas hizinin KESIN kestirimi (enerji geri hesabi) [m]
    snap_window: int = 60               # egim icin pencere (AEC ornegi)
    xdot_tau: float = 0.010             # konum turevi suzgeci [s]
    integ_clamp: float = 2.0
    decel_cap: float = 1.3              # toplam kuvvet talebi <= decel_cap * nominal profil yavaslamasi
    stretch_comp: bool = True           # halat esnemesini mil tork dengesinden telafi et
    dsdx_floor: float = 0.15
    wdot_tau: float = 0.004             # mil ivmesi turev suzgeci [s]
    assist_until: float = 28.0          # angajman destegi bu travel'a kadar [m]
    lateral: str = "equal"              # "equal" (esit gerilim) | "null" (yanal kuvveti sifirla)
    brake_routing: bool = True          # motor limitini asan tork frene gider
    thrust_assumed: float = 100.0e3     # kontrolcunun varsaydigi itki [N]
    fault_detect_delay: float = 0.020   # motor/PCS arizasinin taninma suresi [s]
    twister_detect: bool = True         # turbin arizasi (su basinci) taniniyor mu; False: kontrolcu bilmez
    bsc_takeover_delay: float = 0.020   # AEC kalp atisi kaybindan BSC devralmasina [s]
    seed: int = 20261223
    tasks: dict = field(default_factory=_tasks)
    links: dict = field(default_factory=_links)


@dataclass
class Faults:
    pcs_loss_time: float = -1.0         # paylasimli PCS / kondansator kaybi
    motor_fail_time: float = -1.0       # tek taraf motor/inverter arizasi
    motor_fail_side: str = "port"
    twister_fail_time: float = -1.0     # tek taraf turbin (su kaybi)
    twister_fail_side: str = "port"
    twister_fail_frac: float = 0.05     # ariza sonrasi kalan k orani
    aec_fail_time: float = -1.0         # ana kontrolcu cokmesi -> BSC devralir
    brake_fail_side: str = ""           # "port"/"stbd": o taraf freni yok
    weight_est_error: float = 0.0       # ucak ayar dosyasi agirlik hatasi [kg]


@dataclass
class Limits:
    peak_g: float = 4.5
    peak_hook_load: float = 1.10e6      # [N]
    max_runout: float = 103.0           # [m]
    track_rms: float = 3.0              # [m/s]
    v_bus_max: float = 7500.0           # [V]
    peak_tension: float = 1.0e6         # taraf basina halat gerilimi [N]


@dataclass
class Cycle:
    """Geri sarma ve cevrim suresi (analitik model)."""
    hook_release: float = 6.0           # VARSAYIM: kanca birakma + ucagin teli temizlemesi [s]
    retract_speed: float = 6.0          # VARSAYIM: istenen kablo geri sarma hizi [m/s]
    retract_accel: float = 3.0          # [m/s^2]
    retract_tension: float = 5.0e3      # VARSAYIM: geri sarmada halat gergisi [N]
    retract_plate: float = 0.25         # geri sarmada plaka (surtunmeyi azaltmak icin acik)
    ready_checks: float = 3.0           # VARSAYIM: saglik kontrolu + SCS "Hazir" [s]
    comm_fault_prob: float = 0.0        # geri sarma basina iletisim hatasi olasiligi
    comm_retry: float = 8.0             # hata basina yeniden deneme suresi [s]
    requirement: float = 35.0           # cevrim suresi esigi [s] (SAR 2022: esik 35 s)


@dataclass
class Design:
    ac: Aircraft = field(default_factory=Aircraft)
    deck: Deck = field(default_factory=Deck)
    cable: Cable = field(default_factory=Cable)
    shaft: Shaft = field(default_factory=Shaft)
    twister: Twister = field(default_factory=Twister)
    motor: Motor = field(default_factory=Motor)
    brake: Brake = field(default_factory=Brake)
    pcs: PCS = field(default_factory=PCS)
    sched: Schedule = field(default_factory=Schedule)
    ctrl: Control = field(default_factory=Control)
    faults: Faults = field(default_factory=Faults)
    limits: Limits = field(default_factory=Limits)
    cycle: Cycle = field(default_factory=Cycle)
    t_max: float = 8.0                  # azami simulasyon suresi [s]
    twister_temp: float = -1.0          # <0: ortam sicakligi; recovery dizisinde guncellenir


def default_design() -> Design:
    return Design()


# --------------------------------------------------------------------------
# JSON
# --------------------------------------------------------------------------
_TYPES = {
    "ac": Aircraft, "deck": Deck, "cable": Cable, "shaft": Shaft, "twister": Twister,
    "motor": Motor, "brake": Brake, "pcs": PCS, "sched": Schedule, "ctrl": Control,
    "faults": Faults, "limits": Limits, "cycle": Cycle,
}


def to_dict(d: Design) -> dict:
    return asdict(d)


def from_dict(data: dict, base: Optional[Design] = None) -> Design:
    """Kismi sozluk de olabilir: verilmeyen alanlar `base` (veya varsayilan) kalir."""
    d = base if base is not None else default_design()
    kw = {}
    for f in fields(Design):
        if f.name not in data:
            continue
        val = data[f.name]
        if f.name in _TYPES:
            cur = getattr(d, f.name)
            sub = {}
            for sf in fields(cur):
                if sf.name not in val:
                    continue
                v = val[sf.name]
                if f.name == "ctrl" and sf.name == "tasks":
                    v = {k: replace(cur.tasks.get(k, TaskSpec(k)), **tv) for k, tv in v.items()}
                    v = {**cur.tasks, **v}
                elif f.name == "ctrl" and sf.name == "links":
                    v = {k: replace(cur.links.get(k, LinkSpec(k)), **lv) for k, lv in v.items()}
                    v = {**cur.links, **v}
                sub[sf.name] = v
            kw[f.name] = replace(cur, **sub)
        else:
            kw[f.name] = val
    return replace(d, **kw)


def load(path: str) -> Design:
    with open(path, encoding="utf-8") as fh:
        return from_dict(json.load(fh))


def dump(d: Design, path: str):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(to_dict(d), fh, indent=2, ensure_ascii=False)
        fh.write("\n")


def validate(d: Design) -> None:
    """Yazim hatasi sessizce yok sayilmasin."""
    f, c = d.faults, d.ctrl
    for name in ("motor_fail_side", "twister_fail_side"):
        if getattr(f, name) not in SIDES:
            raise ValueError("faults.%s = %r; gecerli: %s" % (name, getattr(f, name), SIDES))
    if f.brake_fail_side not in ("",) + SIDES:
        raise ValueError("faults.brake_fail_side = %r; gecerli: '', %s" % (f.brake_fail_side, SIDES))
    for name, ok in (("inner_mode", ("bandwidth", "detailed")), ("estimator", ("encoder", "oracle")),
                     ("lateral", ("equal", "null")), ("overrun_policy", ("skip", "queue"))):
        if getattr(c, name) not in ok:
            raise ValueError("ctrl.%s = %r; gecerli: %s" % (name, getattr(c, name), ok))
    if d.sched.runout_mode not in ("bins", "interp"):
        raise ValueError("sched.runout_mode = %r; gecerli: ('bins', 'interp')" % (d.sched.runout_mode,))


def with_(d: Design, **groups) -> Design:
    """Kisa yol: with_(d, ac=dict(mass=12000), faults=dict(pcs_loss_time=0.3))."""
    return from_dict(groups, base=d)

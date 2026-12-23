"""aagsim — kendi yakalama sisteminizi tasarlamak icin iki milli simulator.

Eski `aag` paketi (gercek zamanli zamanlama calismasi) degismeden duruyor;
canli tarayici tezgahi onu kullanir.
"""
from .params import Design, default_design, load, dump, with_
from .sim import run

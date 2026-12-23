#!/usr/bin/env python3
"""Tek dosyalik, bagimsiz tezgah sayfalarini uretir.

  ui/app.html         + ui/engine.js  -> ui/simulator.html  (v1: gercek zamanli yazilim tezgahi)
  ui/tasarim-app.html + ui/aagsim.js  -> ui/tasarim.html    (v2: tasarim tezgahi)

Motorlarin tek kaynagi .js dosyalari; boylece sayfa ile dogrulama kosusu
(ui/verify.mjs, ui/verify_aagsim.mjs) birbirinden ayrismaz.
"""
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))


def build(engine, app, out, name, exports):
    eng = open(os.path.join(HERE, engine)).read()
    eng = re.sub(r"^export\s*\{[^}]*\};?\s*$", "", eng, flags=re.M)
    eng = re.sub(r"^export\s+", "", eng, flags=re.M)
    eng = "const %s = (function(){\n%s\nreturn {%s};\n})();" % (name, eng, ", ".join(exports))
    page = open(os.path.join(HERE, app)).read()
    assert "/* ENGINE */" in page
    page = page.replace("/* ENGINE */", eng)
    path = os.path.join(HERE, out)
    open(path, "w").write(page)
    print(f"{path}  ({len(page)/1024:.1f} KB)")


build("engine.js", "app.html", "simulator.html", "AAG",
      ["defaults", "simulate", "binOf", "gainsOf"])
build("aagsim.js", "tasarim-app.html", "tasarim.html", "AAGSIM",
      ["defaultDesign", "mergeDesign", "validate", "simulate", "cycleTime", "retract",
       "recoverySteps", "recoverySummary", "weightBin", "speedBin", "refProfile",
       "FAULTS", "DEFAULT_SEQUENCE", "TRACE_KEYS", "SIDES"])

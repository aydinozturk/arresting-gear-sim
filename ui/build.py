#!/usr/bin/env python3
"""Tek dosyalik, bagimsiz tezgah sayfalarini uretir.

  ui/app.html         + ui/engine.js  -> ui/simulator.html  (v1: gercek zamanli yazilim tezgahi)
  ui/tasarim-app.html + ui/aagsim.js  -> ui/tasarim.html    (v2: tasarim tezgahi)

Motorlarin tek kaynagi .js dosyalari; boylece sayfa ile dogrulama kosusu
(ui/verify.mjs, ui/verify_aagsim.mjs) birbirinden ayrismaz.
Her sayfanin basina arama motorlari ve sosyal medya onizlemesi icin
<head> bilgisi (aciklama, anahtar kelimeler, Open Graph, JSON-LD) eklenir.
"""
import html
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = "https://aag.aydinozturk.com"
REPO = "https://github.com/aydinozturk/arresting-gear-sim"

KEYWORDS_COMMON = [
    "uçak gemisi", "yakalama sistemi", "uçak gemisi yakalama sistemi", "arresting gear",
    "aircraft carrier arresting gear", "Advanced Arresting Gear", "AAG", "Mk-15",
    "kuyruk kancası", "tailhook", "pandant halatı", "purchase cable", "su türbini",
    "water twister", "endüksiyon motoru", "simülasyon", "simulator", "kontrol sistemi",
    "control system", "gemi mühendisliği", "naval engineering", "denizcilik",
]

PAGES = {
    "tasarim": {
        "path": "/",
        "description": ("Uçak gemisi yakalama sistemi (arresting gear, AAG benzeri) tasarım "
                        "simülatörü: iki mil, su türbini, motor, mekanik fren ve yedek kontrolcü; "
                        "hız ve kaçıklık kestirimi, kabul ölçütleri, boyutlandırma, zarf, arıza "
                        "matrisi ve çevrim süresi tarayıcıda."),
        "og_title": "Uçak Gemisi Yakalama Sistemi Tasarım Tezgâhı",
        "image": "/og-tasarim.jpg",
        "keywords": KEYWORDS_COMMON + [
            "tasarım", "boyutlandırma", "sizing", "mekanik fren", "BSC", "AEC",
            "arıza analizi", "fault analysis", "çevrim süresi", "recovery cycle time",
            "kaçık angajman", "off-center engagement"],
    },
    "simulator": {
        "path": "/simulator.html",
        "description": ("Uçak gemisi yakalama sisteminin gerçek zamanlı kontrol yazılımı "
                        "simülasyonu: görev periyotları, WCET, jitter, overrun, ağ gecikmesi ve "
                        "paket kaybı enjekte edilebilir; watchdog ve bozulmuş mod davranışı."),
        "og_title": "Uçak Gemisi Yakalama Sistemi — Gerçek Zamanlı Yazılım Tezgâhı",
        "image": "/og-rt.jpg",
        "keywords": KEYWORDS_COMMON + [
            "gerçek zamanlı", "real-time", "RTOS", "gömülü yazılım", "embedded software",
            "WCET", "jitter", "watchdog", "zamanlama analizi", "timing analysis"],
    },
}


def head(page_key, title):
    p = PAGES[page_key]
    url = SITE + p["path"]
    img = SITE + p["image"]
    e = lambda s: html.escape(s, quote=True)
    ld = {
        "@context": "https://schema.org",
        "@type": "WebApplication",
        "name": title,
        "alternateName": "Arresting Gear Simulator",
        "url": url,
        "description": p["description"],
        "applicationCategory": "EngineeringApplication",
        "operatingSystem": "Any (web browser)",
        "inLanguage": "tr",
        "isAccessibleForFree": True,
        "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
        "keywords": ", ".join(p["keywords"]),
        "image": img,
        "sameAs": [REPO],
    }
    lines = [
        "<!DOCTYPE html>",
        '<html lang="tr">',
        "<head>",
        '<meta charset="utf-8">',
        '<meta name="description" content="%s">' % e(p["description"]),
        '<meta name="keywords" content="%s">' % e(", ".join(p["keywords"])),
        '<meta name="robots" content="index, follow">',
        '<link rel="canonical" href="%s">' % url,
        '<meta property="og:type" content="website">',
        '<meta property="og:locale" content="tr_TR">',
        '<meta property="og:site_name" content="Yakalama Sistemi Simülasyonu">',
        '<meta property="og:title" content="%s">' % e(p["og_title"]),
        '<meta property="og:description" content="%s">' % e(p["description"]),
        '<meta property="og:url" content="%s">' % url,
        '<meta property="og:image" content="%s">' % img,
        '<meta property="og:image:width" content="1200">',
        '<meta property="og:image:height" content="630">',
        '<meta name="twitter:card" content="summary_large_image">',
        '<meta name="twitter:title" content="%s">' % e(p["og_title"]),
        '<meta name="twitter:description" content="%s">' % e(p["description"]),
        '<meta name="twitter:image" content="%s">' % img,
        '<script type="application/ld+json">%s</script>' % json.dumps(ld, ensure_ascii=False),
    ]
    return "\n".join(lines) + "\n"


def build(engine, app, out, name, exports, page_key):
    eng = open(os.path.join(HERE, engine)).read()
    eng = re.sub(r"^export\s*\{[^}]*\};?\s*$", "", eng, flags=re.M)
    eng = re.sub(r"^export\s+", "", eng, flags=re.M)
    eng = "const %s = (function(){\n%s\nreturn {%s};\n})();" % (name, eng, ", ".join(exports))
    page = open(os.path.join(HERE, app)).read()
    assert "/* ENGINE */" in page
    page = page.replace("/* ENGINE */", eng)
    m = re.search(r"<title>(.*?)</title>", page)
    assert m, "sayfada <title> yok"
    page = head(page_key, html.unescape(m.group(1))) + page
    path = os.path.join(HERE, out)
    open(path, "w").write(page)
    print(f"{path}  ({len(page)/1024:.1f} KB)")


build("engine.js", "app.html", "simulator.html", "AAG",
      ["defaults", "simulate", "binOf", "gainsOf"], "simulator")
build("aagsim.js", "tasarim-app.html", "tasarim.html", "AAGSIM",
      ["defaultDesign", "mergeDesign", "validate", "simulate", "cycleTime", "retract",
       "recoverySteps", "recoverySummary", "weightBin", "speedBin", "refProfile",
       "FAULTS", "DEFAULT_SEQUENCE", "TRACE_KEYS", "SIDES", "FAULT_KINDS", "faultPatch",
       "faultTimes", "runoutFor", "speedCenters"], "tasarim")

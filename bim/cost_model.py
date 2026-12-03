#!/usr/bin/env python3
"""Cost model for the American Bungalow, IFC quantity-driven.
Unit prices are REFERENCE PLACEHOLDERS (typical Swedish small-house level).
Replace ex-works prices with actual factory quotes when they arrive.
Usage: python3 cost_model.py [quantities.json]"""
import json, sys

q = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "american_bungalow_22_quantities.json"))
BOA, BTA = q["boa_m2"], q["bta_m2"]

UP = {
    "bygglov_ritningar_ka":   (60_000, 90_000, 120_000),
    "grundlaggning_per_m2":   (2_300, 2_600, 2_900),
    "modul_exworks_per_m2":  (9_000, 12_000, 15_000),
    "frakt_roro_lastbil":    (100_000, 130_000, 180_000),
    "montering_per_m2":      (1_300, 1_600, 1_900),
    "veranda_paket":         (150_000, 180_000, 220_000),
    "va_el_anslutning":      (100_000, 120_000, 150_000),
}

def calc(i):
    return [
        ("Bygglov, ritningar, konstruktion, KA", UP["bygglov_ritningar_ka"][i], "engang, anvandbar ritning"),
        ("Grundlaggning (platta pa mark)", UP["grundlaggning_per_m2"][i] * 64, "64 m2 fotavtryck"),
        ("Modulhus ex works", UP["modul_exworks_per_m2"][i] * BTA, f"{BTA} m2 BTA, PL pris saknas"),
        ("Frakt (RoRo + lastbil)", UP["frakt_roro_lastbil"][i], "Gdynia -> hamn -> tomt"),
        ("Montering pa plats", UP["montering_per_m2"][i] * BTA, f"{BTA} m2 BTA"),
        ("Veranda (deck + tak + kolonner)", UP["veranda_paket"][i], "18 m2 deck"),
        ("VA, el, anslutningar", UP["va_el_anslutning"][i], "standardanslutning"),
    ]

rows = {label: calc(i) for label, i in [("LOW", 0), ("MID", 1), ("HIGH", 2)]}
out = {"_disclaimer": "Reference placeholder prices, NOT quotes. Ex-works line must be replaced with factory actuals.",
       "boa_m2": BOA, "bta_m2": BTA, "quantities": q, "scenarios": {}}
for label, m in rows.items():
    total = sum(x[1] for x in m)
    out["scenarios"][label] = {
        "items": [{"post": x[0], "kr": x[1], "not": x[2]} for x in m],
        "total_kr": total, "per_m2_boa": round(total / BOA), "per_m2_bta": round(total / BTA)}

json.dump(out, open("cost_report.json", "w"), indent=2, ensure_ascii=False)
for label in ["LOW", "MID", "HIGH"]:
    t = sum(x[1] for x in rows[label])
    print(f"TOTAL {label}: {t:,} kr ({t//BOA:,} kr/m2 BOA)")

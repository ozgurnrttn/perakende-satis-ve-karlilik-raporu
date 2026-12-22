# -*- coding: utf-8 -*-
"""Eurostat'tan perakende ticaret verisini indirir.

Iki kaynak:
  sbs_ovw_act  -- yillik yapisal is istatistikleri: ciro, yeniden satis icin alimlar,
                  brut kar marji, calisan sayisi. NACE G47 (perakende) alt siniflari.
  sts_trtu_m   -- aylik perakende ciro ve hacim endeksleri (donem boyutu icin).

Kullanim: python -P kod/01_indir.py <veri klasoru>
Istek basina bir gosterge + bir yil; hepsi birden istenirse sunucu 413 donuyor.
"""
from __future__ import annotations

import json
import pathlib
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

UC = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data"

SBS_GOSTERGE = {
    "NETTUR_MEUR": "Net ciro (milyon avro)",
    "GM_GD_RS_MEUR": "Yeniden satis mallarinda brut kar marji (milyon avro)",
    "PUR_RS_MEUR": "Yeniden satis icin mal alimlari (milyon avro)",
    "EMP_NR": "Calisan sayisi",
}
SBS_YIL = ["2021", "2022", "2023", "2024"]


def getir(yol: str, parametre: list[tuple[str, str]]) -> dict:
    url = f"{UC}/{yol}?" + urllib.parse.urlencode(parametre)
    for deneme in range(4):
        try:
            with urllib.request.urlopen(url, timeout=120) as y:
                return json.loads(y.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503) and deneme < 3:
                time.sleep(5 * (deneme + 1))
                continue
            raise
    raise RuntimeError(url)


def main() -> None:
    veri = pathlib.Path(sys.argv[1]).resolve()
    veri.mkdir(parents=True, exist_ok=True)

    for gosterge in SBS_GOSTERGE:
        for yil in SBS_YIL:
            hedef = veri / f"sbs_{gosterge}_{yil}.json"
            if hedef.exists():
                print(f"  atlandi {hedef.name}")
                continue
            d = getir("sbs_ovw_act", [("format", "JSON"), ("lang", "EN"),
                                      ("indic_sbs", gosterge), ("time", yil)])
            hedef.write_text(json.dumps(d), encoding="utf-8")
            print(f"  {hedef.name}: {len(d.get('value', {}))} deger")

    # Aylik perakende ciro/hacim endeksi. G47 toplami ve baslica alt gruplar.
    for olcu, ad in [("I21", "endeks")]:
        for gosterge in ["NETTUR", "VOL_SLS"]:   # net ciro, satis hacmi
            hedef = veri / f"sts_{gosterge}.json"
            if hedef.exists():
                print(f"  atlandi {hedef.name}")
                continue
            d = getir("sts_trtu_m", [("format", "JSON"), ("lang", "EN"),
                                     ("indic_bt", gosterge), ("nace_r2", "G47"),
                                     ("s_adj", "CA"), ("unit", olcu),
                                     ("sinceTimePeriod", "2021-01")])
            hedef.write_text(json.dumps(d), encoding="utf-8")
            print(f"  {hedef.name} ({ad}): {len(d.get('value', {}))} deger")


if __name__ == "__main__":
    main()

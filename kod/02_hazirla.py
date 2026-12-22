# -*- coding: utf-8 -*-
"""Eurostat JSON-stat dosyalarini yildiz semaya cevirir.

Tane (grain):
  olcum.csv  -- bir satir = ulke x NACE kodu x yil. Uc NACE duzeyi ic ice durur;
                toplarken tek duzey secilmeli (DAX olculeri bunu yapiyor).
  aylik.csv  -- bir satir = ulke x ay (G47 toplami).
Boyutlar: sektor, ulke, yil, takvim (ay).

Kullanim: python -P kod/02_hazirla.py <veri klasoru> <cikti klasoru>
"""
from __future__ import annotations

import csv
import json
import pathlib
import statistics
import sys

# -P betigin klasorunu sys.path'e koymuyor; adlar.py bizim kendi kodumuz.
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import adlar  # noqa: E402

GOSTERGE_SUTUN = {"NETTUR_MEUR": "ciro_meur", "GM_GD_RS_MEUR": "brut_marj_meur",
                  "PUR_RS_MEUR": "alim_meur", "EMP_NR": "calisan"}
YILLAR = ["2021", "2022", "2023", "2024"]
EN_AZ_ULKE = 5          # olcut medyani icin


def oku(p: pathlib.Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def coz(d: dict):
    """JSON-stat'i (boyut -> kod) sozluklerine acar; indeks satir oncelikli."""
    kod = []
    for b in d["id"]:
        sira = d["dimension"][b]["category"]["index"]
        kod.append([k for k, _ in sorted(sira.items(), key=lambda x: x[1])])
    boy, carpan, c = d["size"], [], 1
    for n in reversed(boy):
        carpan.append(c)
        c *= n
    carpan.reverse()
    for ham, deger in d["value"].items():
        i = int(ham)
        yield {b: kod[k][(i // carpan[k]) % boy[k]] for k, b in enumerate(d["id"])}, deger


def yaz(p: pathlib.Path, satirlar: list[dict]) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("w", encoding="utf-8", newline="") as f:
        y = csv.DictWriter(f, fieldnames=list(satirlar[0]), delimiter=";")
        y.writeheader()
        y.writerows(satirlar)
    print(f"  {p.name}: {len(satirlar)}")


def seviye(k: str) -> int:
    return len(k) - 2                       # G47 -> 1, G471 -> 2, G4711 -> 3


def main() -> None:
    veri = pathlib.Path(sys.argv[1]).resolve()
    cikti = pathlib.Path(sys.argv[2]).resolve() / "model"

    olcum: dict[tuple[str, str, str], dict] = {}
    for gosterge, sutun in GOSTERGE_SUTUN.items():
        for yil in YILLAR:
            for a, deger in coz(oku(veri / f"sbs_{gosterge}_{yil}.json")):
                # EU27 / EA20 gibi toplulastirmalar ulke toplamini iki kere sayardi.
                if a["nace_r2"].startswith("G47") and a["geo"] not in adlar.TOPLULASTIRMA:
                    olcum.setdefault((a["geo"], a["nace_r2"], a["time"]), {})[sutun] = deger

    tam = {k: v for k, v in olcum.items() if v.get("ciro_meur")}
    print(f"yillik: {len(olcum)} satir, cirosu olan {len(tam)}")

    # Kaynakta marji bozuk ulke-yillar: bolum (G47) marj orani %5'in altindayken
    # ciro ile alim arasinda %10'dan genis fark var. Marj disarida, ciro duruyor.
    bozuk = {(g, y) for (g, n, y), v in tam.items()
             if n == "G47" and v.get("brut_marj_meur") is not None and v.get("alim_meur")
             and v["brut_marj_meur"] / v["ciro_meur"] < 0.05
             and 1 - v["alim_meur"] / v["ciro_meur"] > 0.10}
    print("marji kullanilmayan ulke-yil:", sorted(bozuk))
    for (g, _, y), v in tam.items():
        v["marj"] = None if (g, y) in bozuk else v.get("brut_marj_meur")
    print("marji olmayan satir:", sum(v["marj"] is None for v in tam.values()))

    # Olcut: ayni sektor-yil icin ulkelerin marj orani medyani (hedef degil).
    gruplar: dict[tuple[str, str], list[float]] = {}
    for (_, n, y), v in tam.items():
        if v["marj"] is not None:
            gruplar.setdefault((n, y), []).append(v["marj"] / v["ciro_meur"])
    olcut = {k: statistics.median(o) for k, o in gruplar.items() if len(o) >= EN_AZ_ULKE}

    satirlar = []
    for (g, n, y), v in sorted(tam.items()):
        m = olcut.get((n, y)) if v["marj"] is not None else None
        satirlar.append({
            "ulke_kodu": g, "nace_kodu": n, "yil": y, "ciro_meur": v["ciro_meur"],
            "brut_marj_meur": v["marj"], "alim_meur": v.get("alim_meur"),
            "calisan": v.get("calisan"),
            # Oranlar toplamlarin orani; pay ile payda ayni satirlardan gelsin.
            "marj_tabani_meur": v["ciro_meur"] if m is not None else None,
            "beklenen_marj_meur": round(v["ciro_meur"] * m, 4) if m is not None else None,
            "calisan_tabani_meur": v["ciro_meur"] if v.get("calisan") else None})
    yaz(cikti / "olcum.csv", satirlar)

    kodlar = sorted({n for _, n, _ in tam})
    yaz(cikti / "sektor.csv", [
        {"nace_kodu": k, "sektor_adi": adlar.SEKTOR[k], "nace_duzeyi": seviye(k),
         "grup_adi": adlar.SEKTOR[k[:4]] if seviye(k) > 1 else ""} for k in kodlar])

    # Yil karsilastirmasi yalniz dort yilin hepsinde G47 cirosu olan ulkelerle;
    # yoksa kapsama giren ulke "buyume" gibi gorunuyor.
    yil_say: dict[str, int] = {}
    marj_say: dict[str, int] = {}
    for (g, n, _), v in tam.items():
        if n == "G47":
            yil_say[g] = yil_say.get(g, 0) + 1
            marj_say[g] = marj_say.get(g, 0) + (v["marj"] is not None)
    print("marj paneli:", sum(n == len(YILLAR) for n in marj_say.values()), "ulke")

    aylik: dict[tuple[str, str], dict] = {}
    for gosterge, sutun in [("NETTUR", "ciro_endeksi"), ("VOL_SLS", "hacim_endeksi")]:
        for a, deger in coz(oku(veri / f"sts_{gosterge}.json")):
            if a["geo"] not in adlar.TOPLULASTIRMA:
                aylik.setdefault((a["geo"], a["time"]), {})[sutun] = deger
    aylik = {k: v for k, v in aylik.items() if len(v) == 2}
    say: dict[str, int] = {}
    for _, t in aylik:
        say[t] = say.get(t, 0) + 1
    son = max(t for t, n in say.items() if n >= 0.95 * max(say.values()))
    atilan = {t: n for t, n in say.items() if t > son}
    print(f"aylik kesim: {son} ({say[son]} ulke); eksik aylar disarida: {atilan}")
    aylik = {k: v for k, v in aylik.items() if k[1] <= son}

    ulkeler = sorted({g for g, _, _ in tam} | {g for g, _ in aylik})
    yaz(cikti / "ulke.csv", [
        {"ulke_kodu": k, "ulke_adi": adlar.ULKE[k],
         "ab": "AB üyesi" if k in adlar.AB27 else "AB dışı",
         "sabit_panel": "Evet" if yil_say.get(k) == len(YILLAR) else "Hayır",
         "marj_paneli": "Evet" if marj_say.get(k) == len(YILLAR) else "Hayır"}
        for k in ulkeler])
    yaz(cikti / "aylik.csv", [{"ulke_kodu": g, "ay_kodu": t, **v}
                              for (g, t), v in sorted(aylik.items())])
    aylar = sorted({t for _, t in aylik})
    yaz(cikti / "takvim.csv", [
        {"ay_kodu": t, "ay": f"{t}-01", "yil": t[:4],
         "ceyrek": f"{t[:4]} Ç{(int(t[5:]) - 1) // 3 + 1}"} for t in aylar])
    yaz(cikti / "yil.csv", [{"yil": y} for y in sorted(set(YILLAR) | {t[:4] for t in aylar})])


if __name__ == "__main__":
    main()

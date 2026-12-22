# -*- coding: utf-8 -*-
"""Power BI projesi (PBIP) yazar: model (TMDL) + rapor (PBIR).

Desktop'in kabul ettigi bicim deneyerek bulundu; tuzaklar OKU.md'de.
Butun dosyalar UTF-8, BOM'suz yazilir.
"""
from __future__ import annotations

import json
import pathlib
import shutil
import uuid

F = "https://developer.microsoft.com/json-schemas/fabric/item"
R = f"{F}/report/definition"
ARAC = pathlib.Path(__file__).resolve().parent

SEMA = {
    "version": f"{R}/versionMetadata/1.0.0/schema.json",
    "pages": f"{R}/pagesMetadata/1.0.0/schema.json",
    "page": f"{R}/page/1.3.0/schema.json",
    "visual": f"{R}/visualContainer/1.5.0/schema.json",
    "report": f"{R}/report/1.2.0/schema.json",
}
# 4.0.0 yazilirsa Desktop hata vermeden sayfasiz bos rapor aciyor.
PBIR_SURUM = "2.0.0"
TEMA = "CY24SU10"
OZEL_TEMA = "Kurumsal.json"

# Eurostat/NHS/USAspending CSV'leri nokta ondalikli. Kultur verilmezse tr-TR
# "2787.97" degerini 278797 okuyor.
M_TIP = {"string": "type text", "int64": "Int64.Type", "double": "type number",
         "dateTime": "type date"}


def kimlik(tohum: str) -> str:
    """Ayni tohum icin hep ayni lineageTag -- yeniden uretim diff uretmesin."""
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"pbip:{tohum}"))


def _yaz_json(p: pathlib.Path, veri) -> None:
    _yaz_metin(p, json.dumps(veri, indent=2, ensure_ascii=False))


def _yaz_metin(p: pathlib.Path, s: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(s if s.endswith("\n") else s + "\n", encoding="utf-8", newline="")


# ---------------------------------------------------------------- ifadeler

def lit(v) -> dict:
    """Bicim ozelligi degeri."""
    if isinstance(v, bool):
        s = "true" if v else "false"
    elif isinstance(v, (int, float)):
        s = f"{v}D"
    else:
        s = "'" + str(v).replace("'", "''") + "'"
    return {"expr": {"Literal": {"Value": s}}}


def renk(kod: str) -> dict:
    return {"solid": {"color": lit(kod)}}


def nesne(**oz) -> list[dict]:
    return [{"properties": {k: (v if isinstance(v, dict) else lit(v)) for k, v in oz.items()}}]


def alan(tablo: str, sutun: str, olcu: bool = False, ad: str | None = None) -> dict:
    return {
        "field": {"Measure" if olcu else "Column": {
            "Expression": {"SourceRef": {"Entity": tablo}}, "Property": sutun}},
        "queryRef": f"{tablo}.{sutun}",
        "nativeQueryRef": ad or sutun,
    }


def _deger(v) -> dict:
    return {"Literal": {"Value": f"{v}L" if isinstance(v, int)
                        else "'" + v.replace("'", "''") + "'"}}


def _sutun(kaynak: dict, sutun: str) -> dict:
    return {"Column": {"Expression": {"SourceRef": kaynak}, "Property": sutun}}


def _in(tablo: str, sutun: str, degerler: list, disla: bool = False) -> dict:
    kosul: dict = {"In": {"Expressions": [_sutun({"Source": "t"}, sutun)],
                          "Values": [[_deger(d)] for d in degerler]}}
    if disla:
        kosul = {"Not": {"Expression": kosul}}
    return {"Version": 2, "From": [{"Name": "t", "Entity": tablo, "Type": 0}],
            "Where": [{"Condition": kosul}]}


def filtre(ad: str, tablo: str, sutun: str, degerler, disla: bool = False) -> dict:
    d = degerler if isinstance(degerler, list) else [degerler]
    return {"name": ad, "field": _sutun({"Entity": tablo}, sutun), "type": "Categorical",
            "filter": _in(tablo, sutun, d, disla), "howCreated": "User"}


def filtre_ilk_n(ad: str, tablo: str, sutun: str, n: int,
                 olcu_tablosu: str, olcu: str) -> dict:
    alt = {"Version": 2,
           "From": [{"Name": "t", "Entity": tablo, "Type": 0},
                    {"Name": "m", "Entity": olcu_tablosu, "Type": 0}],
           "Select": [{**_sutun({"Source": "t"}, sutun), "Name": "field"}],
           "OrderBy": [{"Direction": 2, "Expression": {"Measure": {
               "Expression": {"SourceRef": {"Source": "m"}}, "Property": olcu}}}],
           "Top": n}
    return {"name": ad, "field": _sutun({"Entity": tablo}, sutun), "type": "TopN",
            "filter": {"Version": 2,
                       "From": [{"Name": "subquery", "Expression": {"Subquery": {"Query": alt}},
                                 "Type": 2},
                                {"Name": "t", "Entity": tablo, "Type": 0}],
                       "Where": [{"Condition": {"In": {
                           "Expressions": [_sutun({"Source": "t"}, sutun)],
                           "Table": {"SourceRef": {"Source": "subquery"}}}}}]},
            "howCreated": "User"}


def filtre_olcu(ad: str, tablo: str, olcu: str, en_cok: int) -> dict:
    """Olcu <= en_cok. Sira olcusuyle birlikte 'mutlak degerce ilk N' icin."""
    return {"name": ad, "type": "Advanced", "howCreated": "User",
            "field": {"Measure": {"Expression": {"SourceRef": {"Entity": tablo}}, "Property": olcu}},
            "filter": {"Version": 2, "From": [{"Name": "m", "Entity": tablo, "Type": 0}],
                       "Where": [{"Condition": {"Comparison": {
                           "ComparisonKind": 4,
                           "Left": {"Measure": {"Expression": {"SourceRef": {"Source": "m"}}, "Property": olcu}},
                           "Right": lit(en_cok)["expr"]}}}]}}


# ---------------------------------------------------------------- gorseller

def _kap(ad, x, y, g, h, v, alt) -> dict:
    vco = v.setdefault("visualContainerObjects", {})
    vco["general"] = nesne(altText=alt)
    return {"$schema": SEMA["visual"], "name": ad,
            "position": {"x": x, "y": y, "z": 0, "width": g, "height": h, "tabOrder": 0},
            "visual": v}


def gorsel(ad: str, tur: str, x: int, y: int, g: int, h: int, roller: dict,
           baslik: str, alt: str, alt_baslik: str | None = None,
           sirala: tuple[dict, str] | None = None, nesneler: dict | None = None,
           filtreler: list[dict] | None = None, esle: str | None = None) -> dict:
    """alt: ekran okuyucu metni, zorunlu. sirala: (alan, 'Descending')."""
    sorgu: dict = {"queryState": {r: {"projections": a} for r, a in roller.items()}}
    if sirala:
        sorgu["sortDefinition"] = {
            "sort": [{"field": sirala[0]["field"], "direction": sirala[1]}],
            "isDefaultSort": False}
    v: dict = {"visualType": tur, "query": sorgu, "drillFilterOtherVisuals": True}
    if nesneler:
        v["objects"] = nesneler
    # Baslik "objects"te degil kapsayicida; orada yazilirsa Desktop otomatik
    # basligini gosteriyor.
    v["visualContainerObjects"] = {"title": nesne(show=True, text=baslik)}
    if alt_baslik:
        v["visualContainerObjects"]["subTitle"] = nesne(show=True, text=alt_baslik)
    if esle:
        v["syncGroup"] = {"groupName": esle, "fieldChanges": True, "filterChanges": True}
    d = _kap(ad, x, y, g, h, v, alt)
    if filtreler:
        d["filterConfig"] = {"filters": filtreler}
    return d


def kart(ad: str, x: int, y: int, g: int, h: int, olcu: dict, baslik: str, alt: str,
         **kw) -> dict:
    return gorsel(ad, "card", x, y, g, h, {"Values": [olcu]}, baslik, alt,
                  nesneler={"labels": nesne(labelDisplayUnits=1, fontSize=24),
                            "categoryLabels": nesne(show=False)}, **kw)


def cubuk(ad: str, x: int, y: int, g: int, h: int, kategori: dict, olculer: list[dict],
          baslik: str, alt: str, yatay: bool = True, seri: dict | None = None,
          azalan: bool = True, etiket: bool = True,
          kategori_sirasi: bool = False, **kw) -> dict:
    """Degere gore sirali cubuk; dikeyde (zaman) kategoriye gore."""
    roller = {"Category": [{**kategori, "active": True}], "Y": olculer}
    if seri:
        roller["Series"] = [seri]
    n = {"labels": nesne(show=etiket, labelDisplayUnits=1),
         "categoryAxis": nesne(showAxisTitle=False, **({"maxMarginFactor": 45} if yatay else {})),
         "valueAxis": nesne(showAxisTitle=False, show=not etiket, labelDisplayUnits=1,
                            gridlineShow=not etiket),
         "legend": nesne(show=bool(seri) or len(olculer) > 1, position="Top")}
    sira = ((olculer[0], "Descending" if azalan else "Ascending") if yatay and not kategori_sirasi
            else (kategori, "Ascending"))
    return gorsel(ad, "clusteredBarChart" if yatay else "clusteredColumnChart",
                  x, y, g, h, roller, baslik, alt, sirala=sira, nesneler=n, **kw)


def cizgi(ad: str, x: int, y: int, g: int, h: int, kategori: dict, olculer: list[dict],
          baslik: str, alt: str, seri: dict | None = None, **kw) -> dict:
    roller = {"Category": [{**kategori, "active": True}], "Y": olculer}
    if seri:
        roller["Series"] = [seri]
    n = {"categoryAxis": nesne(showAxisTitle=False),
         "valueAxis": nesne(showAxisTitle=False, labelDisplayUnits=1),
         "legend": nesne(show=bool(seri) or len(olculer) > 1, position="Top")}
    return gorsel(ad, "lineChart", x, y, g, h, roller, baslik, alt,
                  sirala=(kategori, "Ascending"), nesneler=n, **kw)


def tablo(ad: str, x: int, y: int, g: int, h: int, alanlar: list[dict], sirala: dict,
          baslik: str, alt: str, **kw) -> dict:
    return gorsel(ad, "tableEx", x, y, g, h, {"Values": alanlar}, baslik, alt,
                  sirala=(sirala, "Descending"), **kw)


def dilimleyici(ad: str, x: int, y: int, g: int, h: int, a: dict, baslik: str,
                secili=None, tek: bool = False, liste: bool = False, **kw) -> dict:
    """secili verilirse rapor o degerle acilir."""
    n = {"data": nesne(mode="Basic" if liste else "Dropdown"),
         "header": nesne(show=False),
         "selection": nesne(singleSelect=tek, strictSingleSelect=tek)}
    if secili is not None:
        c = a["field"]["Column"]
        n["general"] = [{"properties": {"filter": {"filter": _in(
            c["Expression"]["SourceRef"]["Entity"], c["Property"], [secili])}}}]
    return gorsel(ad, "slicer", x, y, g, h, {"Values": [{**a, "active": True}]}, baslik,
                  f"{baslik} seçimi. Sayfadaki görselleri süzer.", nesneler=n, **kw)


def metin(ad: str, x: int, y: int, g: int, h: int, yazi: str, punto: int = 10,
          kalin: bool = False, renk_: str = "#5B5B6B") -> dict:
    paragraflar = [{"textRuns": [{"value": s, "textStyle": {
        "fontSize": f"{punto}pt", "fontWeight": "bold" if kalin else "normal",
        "color": renk_}}]} for s in yazi.split("\n")]
    return _kap(ad, x, y, g, h, {
        "visualType": "textbox",
        "objects": {"general": [{"properties": {"paragraphs": paragraflar}}]},
    }, yazi.replace("\n", " "))


def basliklar(on: str, baslik: str, alt: str, g: int = 960) -> list[dict]:
    return [metin(f"{on}_baslik", 24, 2, g, 52, baslik, 20, True, "#2A2350"),
            metin(f"{on}_alt", 24, 54, g, 34, alt, 10)]


# ---------------------------------------------------------------- proje

def _tirnak(yol: str) -> str:
    """Tablo.Sutun; bosluk ya da ozel karakterli ad tek tirnak ister."""
    return ".".join(a if a.isidentifier() else f"'{a}'" for a in yol.split(".", 1))


class Proje:
    def __init__(self, kok: pathlib.Path, ad: str, veri: pathlib.Path,
                 kultur: str = "tr-TR"):
        self.kok, self.ad, self.veri, self.kultur = pathlib.Path(kok), ad, veri, kultur
        self.tablolar: list[tuple[str, str]] = []
        self.iliskiler: list[str] = []
        self.sayfalar: list[dict] = []

    def tablo(self, ad: str, csv: str, sutunlar: list[tuple[str, str]],
              olculer: list[tuple[str, str, str, str]] = (),
              gizli: set[str] = frozenset(), bicim: dict[str, str] | None = None,
              sirala: dict[str, str] | None = None) -> None:
        """sutunlar: ("Görünen=kaynak", tip). olculer: (ad, DAX, biçim, açıklama);
        adı '_' ile başlayan ölçü gizlenir."""
        s = [f"table {ad}", f"\tlineageTag: {kimlik(ad)}", ""]
        tipler = []
        for sad, tip in sutunlar:
            gorunen, _, kaynak = sad.partition("=")
            kaynak = kaynak or gorunen
            tipler.append(f'{{"{kaynak}", {M_TIP[tip]}}}')
            s += [f"\tcolumn '{gorunen}'", f"\t\tdataType: {tip}"]
            if gorunen in gizli:
                s.append("\t\tisHidden")
            if bicim and gorunen in bicim:
                s.append(f"\t\tformatString: {bicim[gorunen]}")
            if sirala and gorunen in sirala:
                s.append(f"\t\tsortByColumn: '{sirala[gorunen]}'")
            s += [f"\t\tlineageTag: {kimlik(ad + '.' + kaynak)}",
                  "\t\tsummarizeBy: none", f"\t\tsourceColumn: {kaynak}", ""]
        for oad, dax, bic, aciklama in olculer:
            s += [f"\t/// {aciklama}", f"\tmeasure '{oad}' = {dax}",
                  f"\t\tformatString: {bic}"]
            if oad.startswith("_"):
                s.append("\t\tisHidden")
            s += [f"\t\tlineageTag: {kimlik(ad + '::' + oad)}", ""]
        s += [f"\tpartition {ad} = m", "\t\tmode: import", "\t\tsource =",
              "\t\t\t\tlet",
              f'\t\t\t\t    Kaynak = Csv.Document(File.Contents(VeriKlasoru & "\\{csv}"), '
              '[Delimiter=";", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),',
              "\t\t\t\t    Basliklar = Table.PromoteHeaders(Kaynak, [PromoteAllScalars=true]),",
              "\t\t\t\t    Tipler = Table.TransformColumnTypes(Basliklar, {"
              + ", ".join(tipler) + '}, "en-US")',
              "\t\t\t\tin", "\t\t\t\t    Tipler"]
        self.tablolar.append((ad, "\n".join(s)))

    def iliski(self, cok: str, tek: str) -> None:
        """'Olcum.ulke_kodu', 'Ulke.ulke_kodu' -- tek yonlu, coktan teke."""
        self.iliskiler.append(f"relationship {kimlik(f'rel:{cok}->{tek}')}\n"
                              f"\tfromColumn: {_tirnak(cok)}\n\ttoColumn: {_tirnak(tek)}\n")

    def sayfa(self, ad: str, baslik: str, gorseller: list[dict],
              etkilesmesin: list[tuple[str, str]] = ()) -> None:
        """Klavye sirasi: listedeki sira. etkilesmesin: (kaynak, hedef) ciftleri."""
        for i, g in enumerate(gorseller):
            g["position"]["z"] = g["position"]["tabOrder"] = i * 1000
        self.sayfalar.append({"ad": ad, "baslik": baslik, "gorseller": gorseller,
                              "etk": list(etkilesmesin)})

    def yaz(self) -> pathlib.Path:
        kok, ad = self.kok, self.ad
        sm, rp = kok / f"{ad}.SemanticModel", kok / f"{ad}.Report"
        for d in (sm, rp):
            if d.exists():
                shutil.rmtree(d)
        _yaz_json(kok / f"{ad}.pbip", {
            "version": "1.0", "artifacts": [{"report": {"path": f"{ad}.Report"}}],
            "settings": {"enableAutoRecovery": True}})

        t = sm / "definition"
        _yaz_json(sm / "definition.pbism", {
            "$schema": f"{F}/semanticModel/definitionProperties/1.0.0/schema.json",
            "version": "4.0", "settings": {}})
        _yaz_json(t / "version.json", {"version": "4.2"})
        _yaz_metin(t / "database.tmdl", "database\n\tcompatibilityLevel: 1567")
        _yaz_metin(t / "expressions.tmdl",
                   "/// CSV klasoru. Proje tasinirsa yalniz bu deger degisir.\n"
                   f'expression VeriKlasoru = "{self.veri}" meta '
                   '[IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]\n'
                   f"\tlineageTag: {kimlik('VeriKlasoru')}")
        _yaz_metin(t / "model.tmdl", "\n".join([
            "model Model", f"\tculture: {self.kultur}",
            "\tdefaultPowerBIDataSourceVersion: powerBI_V3",
            "\tdiscourageImplicitMeasures",
            f"\tsourceQueryCulture: {self.kultur}",
            "\tdataAccessOptions", "\t\tlegacyRedirects", "\t\treturnErrorValuesAsNull",
            "", "ref expression VeriKlasoru", ""]
            + [f"ref table {a}" for a, _ in self.tablolar]))
        _yaz_metin(t / "relationships.tmdl", "\n".join(self.iliskiler))
        for a, govde in self.tablolar:
            _yaz_metin(t / "tables" / f"{a}.tmdl", govde)

        _yaz_json(rp / "definition.pbir", {
            "version": "4.0",
            "datasetReference": {"byPath": {"path": f"../{ad}.SemanticModel"},
                                 "byConnection": None}})
        d = rp / "definition"
        _yaz_json(d / "version.json", {"$schema": SEMA["version"], "version": PBIR_SURUM})
        _yaz_json(d / "report.json", {
            "$schema": SEMA["report"],
            "themeCollection": {
                "baseTheme": {"name": TEMA, "reportVersionAtImport": "5.61",
                              "type": "SharedResources"},
                "customTheme": {"name": OZEL_TEMA, "reportVersionAtImport": "5.61",
                                "type": "RegisteredResources"}},
            "layoutOptimization": "None",
            "resourcePackages": [
                {"name": "SharedResources", "type": "SharedResources", "items": [
                    {"name": TEMA, "path": f"BaseThemes/{TEMA}.json", "type": "BaseTheme"}]},
                {"name": "RegisteredResources", "type": "RegisteredResources", "items": [
                    {"name": OZEL_TEMA, "path": OZEL_TEMA, "type": "CustomTheme"}]}],
            "settings": {"useStylableVisualContainerHeader": True}})
        for kaynak, hedef in [(f"{TEMA}.json", f"SharedResources/BaseThemes/{TEMA}.json"),
                              (OZEL_TEMA, f"RegisteredResources/{OZEL_TEMA}")]:
            h = rp / "StaticResources" / hedef
            h.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ARAC / kaynak, h)

        _yaz_json(d / "pages" / "pages.json", {
            "$schema": SEMA["pages"], "pageOrder": [s["ad"] for s in self.sayfalar],
            "activePageName": self.sayfalar[0]["ad"]})
        for s in self.sayfalar:
            sd = d / "pages" / s["ad"]
            pj = {"$schema": SEMA["page"], "name": s["ad"], "displayName": s["baslik"],
                  "displayOption": "FitToPage", "height": 720, "width": 1280}
            if s["etk"]:
                pj["visualInteractions"] = [{"source": a, "target": b, "type": "NoFilter"}
                                            for a, b in s["etk"]]
            _yaz_json(sd / "page.json", pj)
            for g in s["gorseller"]:
                _yaz_json(sd / "visuals" / g["name"] / "visual.json", g)
        return kok / f"{ad}.pbip"

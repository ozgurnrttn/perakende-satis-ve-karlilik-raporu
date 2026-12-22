# -*- coding: utf-8 -*-
"""Perakende satis ve karlilik raporunun Power BI projesini uretir.

Kullanim: python -P kod/03_pbip.py <model csv klasoru> <pbip klasoru>
"""
from __future__ import annotations

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import pbip  # noqa: E402
from pbip import (alan, basliklar, cizgi, cubuk, dilimleyici, filtre,  # noqa: E402
                  filtre_ilk_n, kart, metin, tablo)

SON_YIL = 2024


def ust(sutun: str) -> str:
    """Uc NACE duzeyi ic ice; yalniz baglamdaki en ust duzey toplanir."""
    return (f"CALCULATE(SUM('Olcum'[{sutun}]), "
            "'Sektor'[NACE düzeyi] = MIN('Sektor'[NACE düzeyi]))")


def model_kur(p: pbip.Proje) -> None:
    TAM, YUZDE, ONDALIK = '"#,0"', '"0.0%"', '"#,0.0"'
    p.tablo("Olcum", "olcum.csv",
            [("ulke_kodu", "string"), ("nace_kodu", "string"), ("yil", "int64"),
             ("ciro_meur", "double"), ("brut_marj_meur", "double"), ("alim_meur", "double"),
             ("calisan", "double"), ("marj_tabani_meur", "double"),
             ("beklenen_marj_meur", "double"), ("calisan_tabani_meur", "double")],
            olculer=[
        ("Ciro (mn €)", ust("ciro_meur"), TAM,
         "Net ciro, milyon avro, cari fiyat (NETTUR_MEUR). Birden çok yıl seçiliyse yılların toplamı."),
        ("Ciro (mlr €)", "DIVIDE([Ciro (mn €)], 1000)", TAM, "Net ciro, milyar avro, cari fiyat."),
        ("Brüt kâr (mn €)", ust("brut_marj_meur"), TAM,
         "Yeniden satış mallarında brüt kâr marjı, milyon avro (GM_GD_RS_MEUR). Marjı bozuk ülke-yıllar hariç."),
        ("_Marj tabanı", ust("marj_tabani_meur"), TAM, "Marjı ve ölçütü olan satırların cirosu; oranların paydası."),
        ("_Beklenen kâr", ust("beklenen_marj_meur"), TAM, "Aynı ciro, sektörün medyan marjıyla çalışsaydı oluşacak brüt kâr."),
        ("Marj oranı", "DIVIDE([Brüt kâr (mn €)], [_Marj tabanı])", YUZDE,
         "Brüt kâr / ciro. Toplamların oranı; satır oranlarının ortalaması değil."),
        ("Ölçüt marj oranı", "DIVIDE([_Beklenen kâr], [_Marj tabanı])", YUZDE,
         "Aynı sektör ve yılda ülkelerin medyan marj oranı, ciroyla ağırlıklı. Kurum hedefi değildir."),
        ("Ölçüt gerçekleşmesi", "DIVIDE([Brüt kâr (mn €)], [_Beklenen kâr])", YUZDE,
         "Gerçekleşen brüt kâr / ölçüte göre beklenen brüt kâr. %100 = medyan ülke düzeyi."),
        ("_Çalışan-yıl", ust("calisan"), TAM, "Yıllar üzerinden toplanan çalışan; yalnız oranlarda kullanılır."),
        ("Çalışan sayısı", "AVERAGEX(VALUES('Yil'[Yıl]), [_Çalışan-yıl])", TAM,
         "Çalışan sayısı (EMP_NR). Stok değişken: birden çok yıl seçiliyse toplam değil yıllık ortalama."),
        ("Çalışan (mn)", "DIVIDE([Çalışan sayısı], 1000000)", ONDALIK, "Çalışan sayısı, milyon kişi."),
        ("Çalışan başına ciro (bin €)",
         "DIVIDE(" + ust("calisan_tabani_meur") + " * 1000, [_Çalışan-yıl])", TAM,
         "Ciro / çalışan, bin avro. Çalışan sayısı olmayan satırların cirosu paya girmez."),
        ("Yıllık ciro değişimi",
         "VAR y = MAX('Yil'[Yıl]) "
         "VAR simdi = CALCULATE([Ciro (mn €)], 'Yil'[Yıl] = y, 'Ulke'[Sabit panel] = \"Evet\") "
         "VAR once = CALCULATE([Ciro (mn €)], 'Yil'[Yıl] = y - 1, 'Ulke'[Sabit panel] = \"Evet\") "
         "RETURN IF(NOT ISBLANK(once) && NOT ISBLANK(simdi), DIVIDE(simdi, once) - 1)", YUZDE,
         "Seçili son yılın bir önceki yıla göre değişimi; yalnız dört yılın hepsinde verisi olan ülkeler."),
        ("Ülke sayısı", "DISTINCTCOUNT('Olcum'[ulke_kodu])", TAM, "Seçimde verisi olan ülke sayısı."),
    ], gizli={"ulke_kodu", "nace_kodu", "yil", "ciro_meur", "brut_marj_meur", "alim_meur",
              "calisan", "marj_tabani_meur", "beklenen_marj_meur", "calisan_tabani_meur"})

    p.tablo("Sektor", "sektor.csv",
            [("nace_kodu", "string"), ("Sektör=sektor_adi", "string"),
             ("NACE düzeyi=nace_duzeyi", "int64"), ("Sektör grubu=grup_adi", "string")],
            gizli={"nace_kodu"})
    p.tablo("Ulke", "ulke.csv",
            [("ulke_kodu", "string"), ("Ülke=ulke_adi", "string"), ("AB durumu=ab", "string"),
             ("Sabit panel=sabit_panel", "string"),
             ("Marj paneli=marj_paneli", "string")], gizli={"ulke_kodu"})
    p.tablo("Yil", "yil.csv", [("Yıl=yil", "int64")])

    def medyan(ic: str) -> str:
        # MEDIANX boş satırı 0 sayar; verisi olmayan ülke medyanı aşağı çekmesin diye önce elenir
        return (f"MEDIANX(FILTER(ADDCOLUMNS(VALUES('Ulke'[ulke_kodu]), \"@d\", {ic}), "
                "NOT ISBLANK([@d])), [@d])")
    p.tablo("Aylik", "aylik.csv",
            [("ulke_kodu", "string"), ("ay_kodu", "string"),
             ("ciro_endeksi", "double"), ("hacim_endeksi", "double")],
            olculer=[
        ("Ciro endeksi", medyan("CALCULATE(AVERAGE('Aylik'[ciro_endeksi]))"), ONDALIK,
         "Net ciro endeksi, 2021=100, takvim etkisinden arındırılmış. Çok ülkede medyan ülke."),
        ("Hacim endeksi", medyan("CALCULATE(AVERAGE('Aylik'[hacim_endeksi]))"), ONDALIK,
         "Satış hacmi endeksi, 2021=100. Çok ülkede medyan ülke."),
        ("Zımni fiyat endeksi",
         medyan("CALCULATE(DIVIDE(SUM('Aylik'[ciro_endeksi]), SUM('Aylik'[hacim_endeksi])) * 100)"),
         ONDALIK, "Ciro endeksi / hacim endeksi x 100. Cironun ne kadarının fiyattan geldiğini gösterir."),
        ("Fiyat endeksi, son ay",
         "VAR son = MAX('Takvim'[Ay]) RETURN CALCULATE([Zımni fiyat endeksi], 'Takvim'[Ay] = son)",
         ONDALIK, "Seçili dönemin son ayındaki zımni fiyat endeksi."),
        ("Hacim endeksi, son 12 ay",
         "VAR son = MAX('Takvim'[Ay]) RETURN CALCULATE([Hacim endeksi], "
         "'Takvim'[Ay] > EDATE(son, -12) && 'Takvim'[Ay] <= son)",
         ONDALIK, "Seçili dönemin son 12 ayının ortalama satış hacmi; mevsim etkisi dengelenir."),
    ], gizli={"ulke_kodu", "ay_kodu", "ciro_endeksi", "hacim_endeksi"})
    p.tablo("Takvim", "takvim.csv",
            [("ay_kodu", "string"), ("Ay=ay", "dateTime"), ("yil", "int64"),
             ("Çeyrek=ceyrek", "string")], gizli={"ay_kodu", "yil"},
            bicim={"Ay": "mmm yyyy"})

    p.iliski("Olcum.ulke_kodu", "Ulke.ulke_kodu")
    p.iliski("Olcum.nace_kodu", "Sektor.nace_kodu")
    p.iliski("Olcum.yil", "Yil.Yıl")
    p.iliski("Aylik.ulke_kodu", "Ulke.ulke_kodu")
    p.iliski("Aylik.ay_kodu", "Takvim.ay_kodu")
    p.iliski("Takvim.yil", "Yil.Yıl")


def sayfalar_kur(p: pbip.Proje) -> None:
    def o(s): return alan("Olcum", s, olcu=True)
    def ay(s): return alan("Aylik", s, olcu=True)
    ulke, sektor, yil = alan("Ulke", "Ülke"), alan("Sektor", "Sektör"), alan("Yil", "Yıl")

    def duzey(ad, n): return filtre(ad, "Sektor", "NACE düzeyi", n)

    def yil_dilimi(ad, x, y, g=200):
        return dilimleyici(ad, x, y, g, 76, yil, "Yıl", secili=SON_YIL, tek=True, esle="yil",
                           filtreler=[filtre(f"f_{ad}", "Yil", "Yıl", [2021, 2022, 2023, 2024])])

    # 1 ------------------------------------------------------------ genel
    g = basliklar("g", "Perakende satış ve kârlılık",
                  "Avrupa perakende ticareti (NACE G47), 2021–2024, cari fiyatlarla avro. "
                  "Kartlar ve sıralamalar seçili yılı gösterir.")
    g.append(yil_dilimi("g_yil", 1056, 12))
    K = [("g_k1", "Ciro (mlr €)", "Ciro (milyar €)", "Seçili yılda toplam net ciro"),
         ("g_k2", "Yıllık ciro değişimi", "Yıllık ciro değişimi", "Dört yılı tam 32 ülke"),
         ("g_k3", "Marj oranı", "Brüt marj oranı", "Brüt kâr / ciro"),
         ("g_k4", "Çalışan (mn)", "Çalışan (milyon)", "Seçili yıldaki çalışan"),
         ("g_k5", "Çalışan başına ciro (bin €)", "Çalışan başına ciro (bin €)", "Ciro / çalışan")]
    for i, (ad, m, b, ab) in enumerate(K):
        g.append(kart(ad, 24 + i * 249, 100, 236, 108, o(m), b, f"{b}: {ab}.", alt_baslik=ab))
    g.append(cubuk("g_ulke", 24, 224, 400, 388, ulke, [o("Ciro (mlr €)")],
                   "En büyük 10 pazar, ciro (milyar €)",
                   "Seçili yılda cirosu en yüksek on ülke, büyükten küçüğe çubuk grafik.",
                   filtreler=[filtre_ilk_n("f_ilk10", "Ulke", "Ülke", 10, "Olcum", "Ciro (mn €)")]))
    g.append(cubuk("g_sektor", 440, 224, 440, 388, sektor,
                   [o("Marj oranı"), o("Ölçüt marj oranı")],
                   "Sektör grubuna göre marj ve ölçüt",
                   "Dokuz sektör grubunun marj oranı ile medyan ülke ölçütü, yan yana çubuklar.",
                   filtreler=[duzey("f_g_grup", 2)]))
    g.append(cubuk("g_yillar", 896, 224, 360, 388, yil, [o("Ciro (mlr €)")],
                   "Yıla göre ciro (milyar €)",
                   "Dört yılın hepsinde verisi olan 32 ülkenin yıllık toplam cirosu.",
                   yatay=False, alt_baslik="Yalnız dört yılı tam 32 ülke; yıl seçiminden etkilenmez",
                   filtreler=[filtre("f_panel", "Ulke", "Sabit panel", "Evet"),
                              filtre("f_g_yillar", "Yil", "Yıl", [2021, 2022, 2023, 2024])]))
    g.append(metin("g_not", 24, 620, 1232, 92,
                   "Kaynak: Eurostat sbs_ovw_act (30.09.2026 güncellemesi) ve sts_trtu_m; indirme 22.12.2026. "
                   "Türkiye yıllık veride yok, aylık endekslerde var.\n"
                   "Ölçüt: aynı sektör ve yılda ülkelerin medyan marj oranı, ciroyla ağırlıklı. Bir kurum hedefi değildir.\n"
                   "Norveç 2021 ve Kuzey Makedonya 2023 marjları kaynakta tutarsız olduğu için kâr oranlarına girmez; ciroları durur.", 9))
    p.sayfa("genel", "Genel bakış", g, etkilesmesin=[("g_yil", "g_yillar")])

    # 2 ------------------------------------------------------------ sektor
    g = basliklar("s", "Sektör kârlılığı",
                  "NACE sınıf düzeyi (4 haneli). Bazı ülkeler küçük sınıfları gizlilik nedeniyle "
                  "yayımlamaz; sınıf toplamı genel toplamın %1–5 altında kalır.", 780)
    g.append(yil_dilimi("s_yil", 824, 12))
    g.append(dilimleyici("s_ulke", 1040, 12, 216, 76, ulke, "Ülke",
                         filtreler=[filtre("f_s_ulke", "Ulke", "Ülke", ["Türkiye", "Moldova"], disla=True)]))
    f3 = "NACE sınıfı"
    g.append(tablo("s_tablo", 24, 100, 760, 604,
                   [alan("Sektor", "Sektör", ad=f3), o("Ciro (mn €)"), o("Brüt kâr (mn €)"),
                    o("Marj oranı"), o("Ölçüt marj oranı"), o("Ölçüt gerçekleşmesi")],
                   o("Ciro (mn €)"), "Sınıf bazında ciro, kâr ve ölçüt",
                   "Her perakende sınıfı için ciro, brüt kâr, marj oranı, ölçüt ve gerçekleşme tablosu.",
                   filtreler=[duzey("f_s1", 3)]))
    g.append(cubuk("s_gercek", 800, 100, 456, 604, sektor, [o("Ölçüt gerçekleşmesi")],
                   "Ölçüt gerçekleşmesi, sınıf bazında",
                   "Perakende sınıflarının ölçüt gerçekleşmesi, büyükten küçüğe.",
                   alt_baslik="%100 = o sınıfta medyan ülkenin marjı",
                   filtreler=[duzey("f_s2", 3)]))
    p.sayfa("sektor", "Sektör kârlılığı", g)

    # 3 ------------------------------------------------------------ ulke
    g = basliklar("u", "Ülke karşılaştırması",
                  "Sektör grubu seçilmezse perakendenin tamamı gösterilir.", 700)
    g.append(yil_dilimi("u_yil", 744, 12))
    g.append(dilimleyici("u_sektor", 960, 12, 296, 76, sektor, "Sektör grubu",
                         filtreler=[duzey("f_u0", 2)]))
    g.append(tablo("u_tablo", 24, 100, 700, 604,
                   [ulke, o("Ciro (mn €)"), o("Marj oranı"), o("Ölçüt gerçekleşmesi"),
                    o("Çalışan sayısı"), o("Çalışan başına ciro (bin €)")],
                   o("Ciro (mn €)"), "Ülke bazında satış, kârlılık ve verimlilik",
                   "Her ülke için ciro, marj oranı, ölçüt gerçekleşmesi, çalışan ve çalışan başına ciro."))
    g.append(cubuk("u_gercek", 740, 100, 516, 380, ulke, [o("Ölçüt gerçekleşmesi")],
                   "Ölçüt gerçekleşmesi", "Ülkelerin ölçüt gerçekleşmesi, büyükten küçüğe.",
                   alt_baslik="%100 = medyan ülke. Marjını yayımlamayan ülkeler yer almaz"))
    g.append(cubuk("u_yillar", 740, 496, 516, 208, yil, [o("Marj oranı"), o("Ölçüt marj oranı")],
                   "Yıla göre marj oranı",
                   "Dört yılda da geçerli marjı olan ülkelerin yıllık marj oranı ve ölçütü.",
                   yatay=False, alt_baslik="Dört yılda da marjı olan 26 ülke; yıl seçiminden etkilenmez",
                   filtreler=[filtre("f_u_panel", "Ulke", "Marj paneli", "Evet"),
                              filtre("f_u_yillar", "Yil", "Yıl", [2021, 2022, 2023, 2024])]))
    p.sayfa("ulke", "Ülke karşılaştırması", g, etkilesmesin=[("u_yil", "u_yillar")])

    # 4 ------------------------------------------------------------ donem
    g = basliklar("d", "Dönem: satış mı arttı, fiyat mı?",
                  "Aylık endeksler, 2021 = 100, takvim etkisinden arındırılmış (mevsimsellik durur). "
                  "Ülke seçilmezse medyan ülke gösterilir.", 960)
    g.append(dilimleyici("d_ulke", 1000, 12, 256, 76, ulke, "Ülke",
                         filtreler=[filtre("f_d0", "Ulke", "Ülke", ["Arnavutluk", "Ukrayna"], disla=True)]))
    g.append(cizgi("d_seyir", 24, 100, 800, 330, alan("Takvim", "Ay"),
                   [ay("Ciro endeksi"), ay("Hacim endeksi")], "Ciro ve satış hacmi endeksi",
                   "Aylık ciro ve satış hacmi endeksleri; aradaki açıklık fiyat artışıdır.",
                   alt_baslik="Çizgiler arasındaki açıklık fiyat artışını gösterir"))
    g.append(cubuk("d_fiyat", 24, 446, 800, 258, alan("Takvim", "Çeyrek"),
                   [ay("Zımni fiyat endeksi")], "Zımni fiyat endeksi, çeyreklik",
                   "Çeyreklere göre zımni fiyat endeksi.", yatay=False,
                   alt_baslik="Ciro endeksi / hacim endeksi × 100"))
    g.append(kart("d_tr", 840, 100, 200, 108, ay("Fiyat endeksi, son ay"), "Türkiye fiyat endeksi",
                  "Türkiye için son aydaki zımni fiyat endeksi.", alt_baslik="Son ay, 2021 = 100",
                  filtreler=[filtre("f_tr1", "Ulke", "Ülke", "Türkiye")]))
    g.append(kart("d_tr2", 1056, 100, 200, 108, ay("Hacim endeksi, son 12 ay"), "Türkiye satış hacmi",
                  "Türkiye için son on iki ayın ortalama satış hacmi endeksi.",
                  alt_baslik="Son 12 ay ortalaması", filtreler=[filtre("f_tr2", "Ulke", "Ülke", "Türkiye")]))
    g.append(cubuk("d_ulkeler", 840, 224, 416, 480, ulke, [ay("Fiyat endeksi, son ay")],
                   "Ülkelere göre fiyat endeksi, son ay",
                   "Türkiye dışındaki ülkelerin son aydaki zımni fiyat endeksi, büyükten küçüğe.",
                   alt_baslik="Türkiye ölçeği bozduğu için yukarıda ayrı",
                   filtreler=[filtre("f_trsiz", "Ulke", "Ülke", ["Türkiye"], disla=True)]))
    p.sayfa("donem", "Dönem", g,
            etkilesmesin=[("d_ulke", t) for t in ("d_tr", "d_tr2", "d_ulkeler")])


if __name__ == "__main__":
    proje = pbip.Proje(pathlib.Path(sys.argv[2]).resolve(), "PerakendeKarlilik",
                       pathlib.Path(sys.argv[1]).resolve())
    model_kur(proje)
    sayfalar_kur(proje)
    print("yazildi:", proje.yaz())

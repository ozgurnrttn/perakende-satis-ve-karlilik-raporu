# -*- coding: utf-8 -*-
"""NACE G47 ve ulke kodlarinin Turkce karsiliklari.

Eurostat etiketleri Ingilizce geliyor; rapor Turkce oldugu icin burada
cevriliyor. Ingilizce ozgun ad modelde ayri sutunda duruyor, izlenebilsin.
"""

SEKTOR = {
    "G47":   "Perakende ticaret (motorlu taşıt hariç)",
    "G471":  "İhtisaslaşmamış mağazalarda perakende",
    "G4711": "Gıda ağırlıklı ihtisaslaşmamış mağazalar",
    "G4719": "Diğer ihtisaslaşmamış mağazalar",
    "G472":  "Gıda, içecek ve tütün mağazaları",
    "G4721": "Meyve ve sebze",
    "G4722": "Et ve et ürünleri",
    "G4723": "Balık ve deniz ürünleri",
    "G4724": "Ekmek, pasta ve şekerleme",
    "G4725": "İçecek",
    "G4726": "Tütün ürünleri",
    "G4729": "Diğer gıda mağazaları",
    "G473":  "Akaryakıt",
    "G4730": "Akaryakıt istasyonları",
    "G474":  "Bilgi ve iletişim ekipmanı",
    "G4741": "Bilgisayar, çevre birimi ve yazılım",
    "G4742": "Telekomünikasyon ekipmanı",
    "G4743": "Ses ve görüntü cihazları",
    "G475":  "Diğer ev eşyaları",
    "G4751": "Tekstil ürünleri",
    "G4752": "Hırdavat, boya ve cam",
    "G4753": "Halı ve yer/duvar kaplamaları",
    "G4754": "Beyaz eşya ve elektrikli ev aletleri",
    "G4759": "Mobilya, aydınlatma ve ev eşyası",
    "G476":  "Kültür ve eğlence ürünleri",
    "G4761": "Kitap",
    "G4762": "Gazete ve kırtasiye",
    "G4763": "Müzik ve video kayıtları",
    "G4764": "Spor malzemeleri",
    "G4765": "Oyun ve oyuncak",
    "G477":  "Diğer ihtisaslaşmış mağazalar",
    "G4771": "Giyim",
    "G4772": "Ayakkabı ve deri ürünleri",
    "G4773": "Eczane",
    "G4774": "Tıbbi ve ortopedik ürünler",
    "G4775": "Kozmetik ve kişisel bakım",
    "G4776": "Çiçek, bitki, tohum ve evcil hayvan",
    "G4777": "Saat ve mücevher",
    "G4778": "Diğer yeni ürünler",
    "G4779": "İkinci el ürünler",
    "G478":  "Tezgâh ve pazarlarda perakende",
    "G4781": "Pazarda gıda, içecek ve tütün",
    "G4782": "Pazarda tekstil, giyim ve ayakkabı",
    "G4789": "Pazarda diğer ürünler",
    "G479":  "Mağaza dışı perakende",
    "G4791": "Posta siparişi ve internet",
    "G4799": "Diğer mağaza dışı perakende",
}

ULKE = {
    "AL": "Arnavutluk", "AT": "Avusturya", "BA": "Bosna-Hersek", "BE": "Belçika",
    "BG": "Bulgaristan", "CH": "İsviçre", "CY": "Kıbrıs", "CZ": "Çekya",
    "DE": "Almanya", "DK": "Danimarka", "EE": "Estonya", "EL": "Yunanistan",
    "ES": "İspanya", "FI": "Finlandiya", "FR": "Fransa", "HR": "Hırvatistan",
    "HU": "Macaristan", "IE": "İrlanda", "IS": "İzlanda", "IT": "İtalya",
    "LT": "Litvanya", "LU": "Lüksemburg", "LV": "Letonya", "MD": "Moldova",
    "ME": "Karadağ", "MK": "Kuzey Makedonya", "MT": "Malta", "NL": "Hollanda",
    "NO": "Norveç", "PL": "Polonya", "PT": "Portekiz", "RO": "Romanya",
    "RS": "Sırbistan", "SE": "İsveç", "SI": "Slovenya", "SK": "Slovakya",
    "TR": "Türkiye", "UA": "Ukrayna", "UK": "Birleşik Krallık", "XK": "Kosova",
}

# Tek tek ulke degil, ulke gruplari. Olcuta ve ulke karsilastirmalarina
# girerlerse ayni ciro iki kere sayilir.
TOPLULASTIRMA = {
    "EU27_2020": "Avrupa Birliği (27 ülke, 2020'den)",
    "EA19": "Avro Alanı (19 ülke)",
    "EA20": "Avro Alanı (20 ülke)",
    "EA21": "Avro Alanı (21 ülke)",
    "EU28": "Avrupa Birliği (28 ülke)",
}

AB27 = {"BE", "BG", "CZ", "DK", "DE", "EE", "IE", "EL", "ES", "FR", "HR", "IT",
        "CY", "LV", "LT", "LU", "HU", "MT", "NL", "AT", "PL", "PT", "RO", "SI",
        "SK", "FI", "SE"}

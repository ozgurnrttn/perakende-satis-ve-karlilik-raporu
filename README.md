# Perakende Satış ve Kârlılık Raporu

34 ülkenin perakende verisini dört sayfalık bir Power BI raporunda topladım: ciro artışının ne kadarı fiyattan geldi, hangi ülke ve sektör olağandan kârlı?

Ayrıntılı anlatım: [ozgurnurettinozturk.com/projeler/perakende-satis-ve-karlilik-raporu](https://ozgurnurettinozturk.com/projeler/perakende-satis-ve-karlilik-raporu)

![Genel bakış](gorsel/genel.png)

## Özet

| | |
|---|---|
| **Sorun** | Perakende cirosundaki artışın ne kadarının satıştan, ne kadarının fiyattan geldiğini ayırmak ve ülke ile sektörlerin kârlılığını adil bir ölçüte göre karşılaştırmak. |
| **Yaklaşım** | Eurostat'ın yıllık yapısal ve aylık endeks verisini yıldız şemalı bir Power BI modelinde birleştirdim. Hedef verisi olmadığı için ölçüt olarak aynı sektör ve yılın medyan ülke marjını kullandım; büyümeyi sabit ülke panelinden hesapladım. |
| **Bulgu** | Medyan ülkede ciro endeksi 2021'e göre 137, hacim endeksi 107. 2024'te brüt marj %28,3; sektör bileşimi eşitlenince Belçika, İsviçre ve Almanya ölçütün %30'dan fazla üstünde, Polonya %32 altında. |
| **Önerilen aksiyon** | Performansı ciroyla değil ciro, hacim ve marjla birlikte izlemek; ülke ve mağaza karşılaştırmalarını ham marjla değil sektör ölçütüyle yapmak. |

## Raporu açma

1. Depoyu indirin ve `pbip/PerakendeKarlilik.pbip` dosyasını Power BI Desktop ile açın (2026 sürümleriyle denendi).
2. **Verileri dönüştür > Parametreleri düzenle** ile `VeriKlasoru` değerini bilgisayarınızdaki `cikti/model` klasörünün tam yolu yapın.
3. **Yenile**'ye basın. Hazır tablolar depoda olduğu için veri indirmeniz gerekmez.

## Model
- `Olcum`: ülke × sektör × yıl. NACE düzeyleri iç içedir; ölçüler bağlamdaki en üst düzeyi toplar.
- `Aylik`: ülke × ay. Ülke seçilmezse medyan ülke gösterilir.
- Boyutlar: `Ulke`, `Sektor`, `Yil`, `Takvim`.

## Kararlar
- **Hedef yerine ölçüt.** Eurostat'ta hedef yoktur. Ölçüt, aynı sektör ve yılda ülkelerin medyan marj oranıdır.
- **Oranlar** toplamların oranıdır; marjı olmayan satırın cirosu paydaya girmez.
- **Büyüme** yalnız dört yılı tam 32 ülkeden, **marj seyri** dört yılda da marjı olan 26 ülkeden hesaplanır.
- Norveç 2021 ve Kuzey Makedonya 2023 marjları kaynakta tutarsız; kâr oranlarından çıkarıldı.
- Aylık seri, en geniş kapsamın %95'inin veri verdiği son ayda (Eylül 2026) kesilir.
- Türkiye yıllık veride yoktur; aylık fiyat etkisi ölçeği bozduğu için ayrı kartta durur.

## Mutabakat
`kod/04_mutabakat.dax` sonuçları ham dosyalardan ayrı hesapla karşılaştırıldı: dört yılın ciro, brüt kâr, marj, ölçüt, çalışan ve büyüme değerleri aynı. 69 ayın medyan ciro, hacim ve fiyat endeksleri de aynı. İlk sürümde `MEDIANX` verisi olmayan ülkeleri 0 sayıyordu; ölçü boş ülkeleri eleyecek biçimde düzeltildi.

## Sayfalar

**Dönem**

![Dönem](gorsel/donem.png)

**Sektör kârlılığı**

![Sektör kârlılığı](gorsel/sektor.png)

**Ülke karşılaştırması**

![Ülke karşılaştırması](gorsel/ulke.png)

## Baştan üretme

```bash
pip install -r requirements.txt
python kod/01_indir.py veri
python kod/02_hazirla.py veri cikti
python kod/03_pbip.py cikti/model pbip
```

`kod/pbip.py` modeli (TMDL) ve sayfaları (PBIR) yazan yardımcı kütüphane. `kod/04_mutabakat.dax` denetim sorguları.

## Veri ve lisans

Eurostat, `sbs_ovw_act` ve `sts_trtu_m`. Kaynak gösterilerek yeniden kullanılabilir (Eurostat yeniden kullanım politikası). Bu depodaki tablolar kaynaktan türetilmiştir; Eurostat hesaplardan sorumlu değildir.

# Yakalama Sistemi Tasarım Tezgâhı — Kullanım Kılavuzu

**Tezgâhı açın:** [aag.aydinozturk.com](https://aag.aydinozturk.com) · Çevrimdışı: [`ui/tasarim.html`](../ui/tasarim.html) dosyasını indirip çift tıklayın (kurulum yok, internet gerekmez).

Bu kılavuz, sayfayı ilk kez açan birinin her şeyi anlayabilmesi için yazıldı. Teknik terimler
geçtiği yerde açıklanıyor; sonda bir [sözlük](#13-sözlük) var.

> **Önemli:** Tezgâhtaki bütün sayılar (motor gücü, fren torku, limitler…) **varsayımdır**.
> Gerçek bir sistemin verisi değildir. Tezgâh, bir tasarım kararının sonucu *nasıl değiştirdiğini*
> görmek içindir; gerçek bir sistemin onayı yerine geçmez.

---

## İçindekiler

1. [Tezgâh ne işe yarar?](#1-tezgâh-ne-işe-yarar)
2. [Yakalama sistemi 2 dakikada](#2-yakalama-sistemi-2-dakikada)
3. [5 adımda ilk kullanım](#3-5-adımda-ilk-kullanım)
4. [Ekranın bölümleri](#4-ekranın-bölümleri)
5. [Sol taraftaki ayarlar](#5-sol-taraftaki-ayarlar)
6. [Sonuç nasıl okunur: geçti mi, kaldı mı?](#6-sonuç-nasıl-okunur-geçti-mi-kaldı-mı)
7. [Grafikler, enerji ve boyutlandırma](#7-grafikler-enerji-ve-boyutlandırma)
8. [Tasarım çalışmaları (alttaki sekmeler)](#8-tasarım-çalışmaları-alttaki-sekmeler)
9. [Hazır durumlar ne gösteriyor?](#9-hazır-durumlar-ne-gösteriyor)
10. [Tasarımı kaydetmek ve paylaşmak](#10-tasarımı-kaydetmek-ve-paylaşmak)
11. [Örnek: kendi sistemimi boyutlandırıyorum](#11-örnek-kendi-sistemimi-boyutlandırıyorum)
12. [Sık sorulan sorular](#12-sık-sorulan-sorular)
13. [Sözlük](#13-sözlük)

---

## 1. Tezgâh ne işe yarar?

Bir uçak gemisine inen uçağı yaklaşık **100 metrede, 2–3 saniyede** durduran sistemi
bilgisayarda tasarlayıp denemenizi sağlar. Bir ayarı değiştirdiğiniz anda tezgâh yakalamayı
baştan hesaplar (yaklaşık 0,05 saniyede) ve şunları gösterir:

- uçak durdu mu, kaç metrede durdu, pilot ne kadar sarsıldı (g),
- halat, kanca, motor, fren ve elektrik sistemi ne kadar zorlandı,
- bir parça bozulursa ne olur,
- bu tasarım hangi uçak ağırlığı ve hızında çalışır, hangisinde çalışmaz,
- donanımı hangi büyüklükte seçmeniz gerekir.

---

## 2. Yakalama sistemi 2 dakikada

```
              güverte (yukarıdan)
   İSKELE tamburu ●───────────┐
                              │  pandant halatı
              uçak ──────► ───┤  (kanca buraya takılır)
                              │
   SANCAK tamburu ●───────────┘
```

1. Uçağın arkasındaki **kanca**, güvertede enine gerilmiş **halata** (pandant) takılır.
2. Halatın iki ucu güverte altındaki iki **tambura** sarılıdır: biri sol tarafta (**iskele**),
   biri sağ tarafta (**sancak**). Uçak ilerledikçe halat çekilir, tamburlar döner.
3. Her tamburun miline üç şey bağlıdır; uçağın hareket enerjisini bunlar yok eder:
   - **Su türbini:** tamburla dönen bir pervane suyu çalkalar, enerjinin büyük kısmını suya ısı
     olarak verir. Gücü bir **plaka** ile ayarlanır (plaka açıldıkça frenleme artar).
   - **Elektrik motoru:** hassas ayarı yapar. Frenlerken elektrik üretir; yakalamanın başında
     ise tamburu döndürerek uçağa yardım eder (**angajman desteği**).
   - **Mekanik fren:** yedek. Normalde az kullanılır; motor bozulursa devreye girer.
4. **Ana kontrolcü (AEC)** her milisaniyede uçağın ne kadar yavaşlaması gerektiğini hesaplar,
   motora ve türbine komut verir. Çökerse **yedek kontrolcü (BSC)** devralır ve freni sürer.
5. Motorlar **PCS** (güç dönüştürme sistemi, yani inverterler) ile sürülür. Motorların ürettiği
   elektrik **DC bara**ya gider; fazlası bir dirençte yakılır (**enerji boşaltma**).
6. Sistem uçağın hızını önceden bilmez: tamburun dönüşünden **kestirir** (ilk 6 metrede geçici,
   18 metrede kesin). Uçağın ağırlığını ise operatörün girdiği uçak tipinden alır.
7. Kestirilen hıza göre bir **hedef kaçış** (durma mesafesi) seçilir ve uçak o mesafede
   durdurulmaya çalışılır.

---

## 3. 5 adımda ilk kullanım

1. **Sayfayı açın.** Varsayılan durum yüklenir: 22 ton, 65 m/s, merkezde. Sağ üstte
   "TÜM PARAMETRELER VARSAYIM" yazar.
2. **"▶ Oynat"a basın.** Güverte görünümünde uçağın halatı çekip durduğunu izleyin.
3. **Sağdaki "Kabul ölçütleri"ne bakın.** Yeşil **GEÇTİ** = bütün limitler sağlandı.
4. **Bir ayar değiştirin.** Örneğin soldan "Temas hızı"nı 78 m/s'ye çekin. Sonuç anında
   yenilenir; hangi limitin zorlandığına bakın.
5. **Bir hazır duruma tıklayın.** Örneğin "PCS kaybı — fren yok": motor bozulduğunda fren de
   yoksa uçağın durmadığını göreceksiniz. Başa dönmek için "Nominal"e tıklayın.

---

## 4. Ekranın bölümleri

### 4.1 Üst kısım ve hazır durumlar

![Üst kısım](img/kilavuz/header.jpg)

- **Başlık ve açıklama.**
- Sağ üstte **hesap bilgisi**: "1351 nokta · 32 ms" = yakalama 1351 zaman noktasında, 32
  milisaniyede hesaplandı.
- **"Gerçek zamanlı yazılım tezgâhı (v1) →"**: eski, yazılım zamanlamasına odaklı tezgâha gider
  (bkz. [SSS](#12-sık-sorulan-sorular)).

![Hazır durumlar](img/kilavuz/presets.jpg)

**Hazır durum düğmeleri:** tek tıkla bilinen bir senaryo yükler. Seçili olan turuncu görünür.
Herhangi bir ayarı elle değiştirdiğinizde seçim kalkar. Ne gösterdikleri: [bölüm 9](#9-hazır-durumlar-ne-gösteriyor).

### 4.2 Güverte — yukarıdan görünüm

![Güverte görünümü](img/kilavuz/deck.jpg)

- **Turuncu çizgi** iskele halatı, **mavi çizgi** sancak halatı. Kalınlıkları o andaki gerilimi
  gösterir; değerler sol kenarda yazar (ör. "İSKELE 342 kN").
- **Uçak simgesi** halatın ortasında. Uçak merkezden kaçık indiyse çizgiler eşit olmaz ve
  kırmızı bir **yanal kuvvet** oku çıkar.
- **"v₀ geçici" / "v₀ kesin"** üçgenleri: hızın kestirildiği iki an.
- **"hedef … m"** (turuncu kesikli): kontrolcünün seçtiği durma mesafesi.
  **"limit 103 m"** (kırmızı kesikli): aşılmaması gereken mesafe.
- Alttaki **oynatma çubuğu**: "▶ Oynat" ile oynatın, kaydırıcıyla istediğiniz ana gidin.
  Sağdaki düğme oynatma hızını değiştirir (0,1× – 0,25× – 0,5× – 1×). Kaydırıcıyı nereye
  getirirseniz göstergeler, tork çubukları ve grafiklerdeki dikey çizgi o anı gösterir.

### 4.3 Anlık göstergeler

![Anlık göstergeler](img/kilavuz/tele.jpg)

Kaydırıcının gösterdiği andaki değerler:

| Gösterge | Anlamı |
|---|---|
| T | Kancanın halata takılmasından bu yana geçen süre |
| TRAVEL | Uçağın o ana kadar aldığı yol |
| HIZ | Uçağın gerçek hızı |
| REFERANS | Kontrolcünün o an istediği hız |
| KESTİRİLEN | Kontrolcünün tamburdan kestirdiği hız |
| YAVAŞLAMA | Pilotun hissettiği yavaşlama (g) |
| KANCA YÜKÜ | Kancanın uçağı çektiği kuvvet |
| YANAL KUVVET | Uçağı yana iten kuvvet (kaçık inişte) |
| DC BARA | Elektrik hattının gerilimi |
| KONTROLCÜ | O an kim sürüyor: AEC (ana) ya da BSC (yedek) |
| V₀ KESTİRİMİ | Hız kestiriminin durumu: bekliyor / geçici / kesin |

### 4.4 İki mil — anlık tork dağılımı

![İki milin tork dağılımı](img/kilavuz/shafts.jpg)

Her mil (iskele, sancak) için o an kimin ne kadar frenlediği:

- **Turkuaz:** su türbini,
- **Mor:** motor. **Sağa** uzanırsa frenliyor, **sola** uzanırsa tamburu döndürüp uçağa
  yardım ediyor (yakalamanın başında böyle olur),
- **Kırmızı:** mekanik fren.

Solda o milin devri (rpm) ve halat gerilimi yazar. Motor satırındaki mor kesikli çizgiler motorun tork limitidir (iki yönde).

### 4.5 Olaylar şeridi

![Olaylar şeridi](img/kilavuz/events-bad.jpg)

Zaman boyunca dört satır:

- **arıza:** bir parçanın bozulduğu an,
- **BSC sürüyor:** yedek kontrolcünün devrede olduğu aralık,
- **fren devrede:** mekanik frenin çalıştığı aralık,
- **kestirim:** hızın kestirildiği anlar ve değerleri (ör. "v₀ geçici 58,4 → kesin 64,9 m/s").

Altındaki cümle olanları özetler (ör. "Arıza yok. Görevler: AEC 2707 kez…").

---

## 5. Sol taraftaki ayarlar

![Sol taraftaki ayarlar](img/kilavuz/aside.jpg)

Sol sütun aşağı kaydırılabilir. Her ayar değiştiğinde yakalama yeniden hesaplanır. "(taraf)"
yazan değerler **bir milin** değeridir; sistemde iki tane vardır.

### Uçak

| Ayar | Ne demek | Ne zaman değiştirirsiniz |
|---|---|---|
| Kanca ağırlığı | Uçağın ağırlığı (8–30 ton) | Farklı uçak tiplerini denemek için |
| Temas hızı | Kancanın halata takıldığı andaki hız (45–82 m/s) | Hızlı/yavaş iniş |
| Merkez hattından kaçıklık | Uçağın güverte ortasından ne kadar yanda indiği. + iskele, − sancak | Kaçık iniş yüklerini görmek |
| Ağırlık bilgisi hatası | Operatörün girdiği ağırlık ile gerçeğin farkı | Yanlış uçak tipi girilirse ne olur? |
| Motor itkisi | Pilot yakalama sırasında gazı açık tutar (uçak halatı kaçırırsa tekrar kalkabilsin diye). Ne zaman rölantiye aldığı | Normalde "tam gaz" kalsın |

### Su türbini

| Ayar | Ne demek |
|---|---|
| Türbin katsayısı k | Türbinin büyüklüğü/gücü. Büyüdükçe daha çok frenler |
| Plaka — ağırlık sınıfı N | O ağırlık sınıfında plakanın ne kadar açık olacağı (0,25–1). Yakalamadan önce ayarlanır. Başlıktaki sınıf, seçili uçağın sınıfıdır |
| Su kütlesi | Türbindeki su miktarı. Art arda inişlerde suyun ne kadar ısınacağını belirler |

### Motor ve güç sistemi

| Ayar | Ne demek |
|---|---|
| Motor tork limiti | Motorun verebileceği en büyük tork. Büyüdükçe motor (ve inverter) büyür, pahalanır |
| DC bara | İki motor aynı elektrik hattını mı paylaşıyor, ayrı ayrı mı? Ortak hatta bir motorun ürettiği enerjiyi diğeri kullanabilir |
| Kondansatör bankası | Elektrik enerjisini geçici olarak depolayan bankanın büyüklüğü |

### Mekanik fren (BSC)

| Ayar | Ne demek |
|---|---|
| Fren torku | Yedek frenin gücü. 0 yaparsanız fren yok demektir |
| Hidrolik gecikme | Frene komut verildikten sonra tam kuvvete ulaşma süresi |

### Kontrol yazılımı

| Ayar | Ne demek |
|---|---|
| Angajman desteği α | Yakalamanın başında motorun tamburu ne kadar döndürüp yardım edeceği. 0 = yardım yok |
| Hız kestirimi | Hızın nasıl kestirildiği: **iki aşamalı** (önerilen), **tek anlık örnek** (basit, hatalı) ya da **gerçek değer** (karşılaştırma için; gerçekte yoktur) |
| Hedef kaçış (hıza göre) | **Hız sınıfı basamakları:** hedef mesafe hız aralığı içinde sabit. **Sürekli:** hedef mesafe hızla yumuşakça değişir (önerilen, bkz. [8.5](#85-hız-çizelgesi)) |
| Kesin hız kestirimi | Kesin hız tahmininin kaç metrede yapılacağı |
| Taraf gerilimleri | **Eşit gerilim:** iki halat eşit çekilir. **Yanal kuvveti sıfırla:** kaçık inişte iki taraf farklı çekilir |
| Tork yönlendirme | **Motor önce, fazlası frene:** motor yetmezse fren yardım eder. **Fren yalnızca arızada:** fren sadece bir şey bozulunca çalışır |
| Türbin arızası tanıma | Türbin bozulursa kontrolcü bunu fark edebiliyor mu? |

### Arızalar

| Ayar | Ne demek |
|---|---|
| Arıza anı | Seçilen arızanın kaçıncı saniyede olacağı (0–2,5 s) |
| PCS (güç sistemi) kaybı | İki motorun da gücü kesilir |
| Motor / inverter arızası | Tek taraftaki motor bozulur |
| Su türbini arızası | Tek taraftaki türbin gücünün çoğunu kaybeder |
| Ana kontrolcü (AEC) çökmesi | Ana bilgisayar durur, yedek (BSC) devralır |
| Fren yok | Bir taraftaki fren hiç çalışmaz (Uçak grubunun altında) |

### Tasarım dosyası

**JSON indir / JSON yükle / Varsayılan** — bkz. [bölüm 10](#10-tasarımı-kaydetmek-ve-paylaşmak).

---

## 6. Sonuç nasıl okunur: geçti mi, kaldı mı?

![Kabul ölçütleri — geçen durum](img/kilavuz/checks.jpg)

Her yakalama altı ölçüte göre değerlendirilir. Her kutuda **ölçülen değer / limit** yazar.
Kutunun solundaki çizgi **yeşil** ise sağlandı, **kırmızı** ise aşıldı.

| Ölçüt | Limit | Neden önemli |
|---|---|---|
| Kaçış | ≤ 103 m | Uçak güvertenin sonuna gelmeden durmalı |
| Tepe yavaşlama | ≤ 4,5 g | Pilotun ve uçak gövdesinin dayanabileceği sarsıntı |
| Kanca yükü | ≤ 1100 kN | Kancanın ve uçak gövdesinin dayanımı |
| Halat gerilimi | ≤ 1000 kN | Halat kopmamalı |
| Hız izleme RMS | ≤ 3 m/s | Uçak, kontrolcünün istediği hız eğrisini ne kadar iyi izledi (kalite ölçütü) |
| DC bara | ≤ 7500 V | Elektrik sisteminin dayanımı |

Uçak hiç durmazsa sonuç **"durmadı"** olur ve yakalama kalır.

![Kabul ölçütleri — kalan durum](img/kilavuz/checks-bad.jpg)

Hepsi sağlanırsa yeşil **GEÇTİ**, biri bile aşılırsa kırmızı **KALDI** yazar. Yukarıdaki
örnekte ("Türbin arızası — tanınmıyor") uçak 141 metrede durmuş: kaçış ve hız izleme limitleri
aşılmış.

Altındaki cümle şunları anlatır:
- uçağın kaç metrede, kaçıncı saniyede durduğunu,
- kestirilen hızı gerçekle karşılaştırmasını ("hata −0,06"),
- seçilen ağırlık/hız sınıfını, plaka açıklığını, angajman desteğini ve hedef kaçışı.

---

## 7. Grafikler, enerji ve boyutlandırma

![Altı grafik](img/kilavuz/charts.jpg)

| Grafik | Ne gösterir |
|---|---|
| Hız, referans ve kestirim | Uçağın hızı (turuncu), kontrolcünün istediği hız (kesikli) ve kestirilen hız (mor). İkisi ne kadar yakınsa kontrol o kadar iyi |
| Kanca yükü ve halat gerilimleri | Kanca yükü (beyaz) ve iki halatın gerilimi; kesikli kırmızı çizgi limit |
| İskele / sancak mili torku | Her milde türbin, motor ve frenin zaman içindeki payı. Motorun eksiye inmesi = tamburu döndürüp yardım etmesi |
| Yavaşlama | Pilotun hissettiği g; kesikli çizgi 4,5 g limiti |
| DC bara gerilimi | Elektrik hattının gerilimi; turuncu kesikli = enerji boşaltma başlama eşiği, kırmızı = limit |

![Enerji, çevrim süresi ve boyutlandırma](img/kilavuz/energy.jpg)

- **Enerji paylaşımı:** uçağın hareket enerjisinin ne kadarını türbinin, motorun, frenin ve
  sürtünmenin yok ettiği. Normalde türbin %70 civarında pay alır.
- **Çevrim süresi:** bir sonraki uçağın inebilmesi için geçen süre: kancanın bırakılması,
  halatın geri sarılması ve kontroller. Eşiğin (35 s) altında kalmalı.
- **Boyutlandırma tablosu:** bu yakalamada her parçanın gördüğü **en büyük** değer (motor torku,
  gücü, akımı, fren torku, mil devri, halat gerilimi…) ve sağda limiti. Donanım seçerken bu
  değerlere bakılır. Ama tek bir yakalamaya değil, **zarfın tamamına** bakmak gerekir
  ([8.1](#81-zarf)).

---

## 8. Tasarım çalışmaları (alttaki sekmeler)

Sayfanın en altındaki bölüm, tek bir yakalamayı değil **çok sayıda yakalamayı** birden dener.
Hepsi **sol taraftaki geçerli tasarımla** çalışır. Önce tasarımı ayarlayın, sonra çalışmayı
başlatın. Çalışırken yandaki sayaç ilerler ("bitti: 160").

### 8.1 Zarf

![Zarf](img/kilavuz/zarf.jpg)

**Soru:** Bu tasarım hangi uçak ağırlığı ve hızında çalışıyor?

- **"Zarfı hesapla"ya basın.** 10 ağırlık (8–26 t) × 16 hız (50–80 m/s) = 160 yakalama.
  Yaklaşık 10 saniye sürer.
- **Renkler:** **yeşil** geçti; **turuncu** yalnızca kalite ölçütlerinden kaldı (RMS, g, kanca,
  gerilim); **kırmızı** kaçış limitini aştı ya da durmadı.
- Hücrelerdeki sayıyı yandaki menüden seçin: kaçış, tepe g, RMS, kanca yükü ya da hız kestirim
  hatası.
- **Bir hücreye tıklayın:** o yakalama yukarıda açılır, ayrıntısını inceleyebilirsiniz.
- Altta **kaç noktanın geçtiği**, **kalma nedenleri** ve **zarf boyunca her büyüklüğün en
  büyüğü** yazar. Donanımı bu tabloya göre seçin.

### 8.2 Arıza matrisi

![Arıza matrisi](img/kilavuz/flt.jpg)

**Soru:** Geçerli uçakta bir parça bozulursa ne olur?

"Arıza matrisini koş" dokuz durumu dener: arıza yok, PCS kaybı (0,3 s ve 1,2 s), tek motor,
tek türbin (tanınan ve tanınmayan), AEC çökmesi, fren yok + PCS kaybı, ağırlık bilgisi −4000 kg.
Her satırda sonuç, kaçış, tepe g, RMS ve fren torku yazar. **"aç"** düğmesi o durumu yukarıda açar.

### 8.3 Ardışık iniş

![Ardışık iniş](img/kilavuz/rec.jpg)

**Soru:** Uçaklar art arda indiğinde sistem yetişiyor mu, su aşırı ısınıyor mu?

- Uçak sayısını (14 / 28 / 40) ve iki iniş arasındaki süreyi (35–60 s) seçip "Ardışık inişi
  koş"a basın.
- **Turuncu noktalar:** her uçağın çevrim süresi. Sarı kesikli çizgi (eşik) altında kalmalı.
- **Turkuaz çizgi:** su sıcaklığı. Kırmızı kesikli çizgi (sınır) altında kalmalı.
- Altta özet: hepsi geçti mi, en uzun çevrim, en yüksek sıcaklık.

### 8.4 Arıza anı

![Arıza anı taraması](img/kilavuz/fts.jpg)

**Soru:** Aynı arıza yakalamanın *hangi anında* olursa en tehlikeli?

Arıza matrisi arızayı yalnızca birkaç sabit anda dener. Bu sekme ise aynı arızayı 0 ile 2,5
saniye arasında her 50 ms'de bir dener.

- Arıza türünü seçin, "Arıza anını tara"ya basın.
- Eğriler her büyüklüğün **kendi limitine oranıdır**: **1'in üstü = limit aşıldı.**
- Altta en kötü anlar ve kalınan aralıklar yazar. **Grafiğe** ya da **"aç"**a tıklayınca o an
  yukarıda açılır.

Örnek (yukarıdaki görüntü, 10 t / 80 m/s, PCS kaybı): güç temas anında kesilirse yavaşlama
**8,9 g** (limitin neredeyse iki katı); 0,3 saniyede kesilirse 4,6 g. Neden: yakalamanın ilk
anlarında motor tamburu döndürüp uçağa yardım eder, fren ve türbin bu işi yapamaz. Tasarım
dersi: tambur ataletini küçük tutun.

### 8.5 Hız çizelgesi

![Hız çizelgesi karşılaştırması](img/kilavuz/spd.jpg)

**Soru:** Hedef durma mesafesini hıza göre basamaklı mı seçmeli, yumuşak mı?

- "Hız çizelgesini karşılaştır" geçerli ağırlıkta 50–80 m/s arasını iki biçimde dener.
- **Turuncu (basamaklı):** testere dişi şeklinde. Hız sınırının hemen altındaki (daha yavaş!)
  uçak daha sert durduruluyor; hız tahminindeki birkaç cm/s'lik hata yarım g fark yaratıyor.
- **Turkuaz (sürekli):** düzgün, sıçrama yok.
- **"Sürekli çizelgeyi tasarıma uygula"** seçimi tasarıma geçirir. Kendi tasarımınızda önerilen
  budur.

---

## 9. Hazır durumlar ne gösteriyor?

| Düğme | Ne olur | Sonuç | Ne öğretir |
|---|---|---|---|
| Nominal | 22 t, 65 m/s, merkezde, arıza yok | GEÇTİ — 97,6 m, 3,05 g | Referans durum |
| Kaçık angajman +4 m | Uçak 4 m yanda iner | GEÇTİ — halat gerilimi 407 → 505 kN | Kaçık iniş bir halatı daha çok zorlar |
| Hafif uçak 8 t @ 68 m/s | Hafif ve hızlı uçak | KALDI (RMS) | Sistem ağır uçağa göre ayarlı; hafif uçağı iyi izleyemiyor |
| … hafif köşe tasarımıyla | Aynı uçak, hafif uçağa göre ayarlanmış plaka ve destek | GEÇTİ | Ayar değişikliğiyle düzelir |
| PCS kaybı — fren devrede | 0,3 s'de motor gücü kesilir | KALDI (RMS) ama 99,3 m'de duruyor | Fren yedeği uçağı güvenle durdurur |
| PCS kaybı — fren yok | Motor gücü kesilir, fren de yok | KALDI — uçak **durmuyor** | Yedek fren şart |
| Türbin arızası — tanınmıyor | Türbin bozulur, kontrolcü fark etmez | KALDI — 141 m | Arızayı *fark etmek* hızdan önemli |
| AEC çökmesi → BSC | Ana bilgisayar 0,5 s'de durur | GEÇTİ — BSC devralıyor | Sıcak yedek kontrolcü işe yarıyor |
| Ağırlık bilgisi −4000 kg | 16 t uçak, 12 t girilmiş | KALDI — 106 m | Yanlış ağırlık girişi tehlikeli |
| Tek anlık hız örneği | Basit hız kestirimi | KALDI (RMS) — hız 71 m/s sanılıyor | İki aşamalı kestirim gerekli |
| Güç kaybı temas anında — 10 t @ 80 | Güç tam temas anında kesilir | KALDI — **8,9 g** | En tehlikeli an yakalamanın başı ([8.4](#84-arıza-anı)) |
| Hız sınırının altı 63,9 m/s (basamaklı) | Hız sınıf sınırının hemen altında | GEÇTİ — hedef 82 m, 3,54 g | Basamak yüzünden kısa hedef, sert duruş |
| … sürekli hız çizelgesiyle | Aynı uçak, sürekli çizelge | GEÇTİ — hedef 89 m, 3,28 g | Daha yumuşak duruş ([8.5](#85-hız-çizelgesi)) |

---

## 10. Tasarımı kaydetmek ve paylaşmak

Sol sütunun en altındaki **Tasarım dosyası** grubunda:

- **JSON indir:** bütün ayarları bir dosyaya kaydeder. Sonra yükleyebilir ya da birine
  gönderebilirsiniz.
- **JSON yükle:** kayıtlı bir tasarımı açar. Depodaki [`designs/`](../designs) klasöründeki
  örnekler de yüklenebilir.
- **Varsayılan:** her şeyi başlangıç değerlerine döndürür.

Aynı dosya bilgisayarda Python sürümüyle de çalışır (tezgâh ile Python aynı sonucu verir):

```bash
python3 -m aagsim arrest   --design tasarimim.json                   # tek yakalama
python3 -m aagsim envelope --design tasarimim.json                   # zarf
python3 -m aagsim faultsweep --design tasarimim.json --kind pcs      # arıza anı taraması
```

Ayrıntılar: [`docs/tasarim-simulatoru.md`](tasarim-simulatoru.md).

---

## 11. Örnek: kendi sistemimi boyutlandırıyorum

1. **Hedefi belirleyin.** Sisteminiz hangi uçakları yakalayacak? En hafif ve en ağır uçak, en
   yüksek iniş hızı ve güvertede kaç metre durma mesafesi var?
2. **Başlangıç noktası.** "Varsayılan"a basın. Su türbini, motor ve fren değerlerini kendi
   tahminlerinizle değiştirin.
3. **Zarfı hesaplayın.** Kırmızı hücreler varsa:
   - hızlı uçakta kaçış aşılıyorsa → türbin katsayısını ya da motor torkunu artırın,
   - hafif uçakta g aşılıyorsa → hafif sınıfın plakasını kısın, angajman desteğini artırın,
   - turuncu (RMS) hücreler → genelde kontrol ayarı; plaka ve destek değerlerini sınıf sınıf
     deneyin.
4. **Arızaları deneyin.** Arıza matrisini koşun. Sonra **Arıza anı** sekmesinde en hafif ve en
   hızlı uçak için PCS kaybını ve AEC çökmesini tarayın. Yakalamanın başında sorun varsa tambur
   ataletini (mil) küçültmeyi ve motor yedekliğini düşünün.
5. **Hız çizelgesini sürekli yapın.** "Hız çizelgesi" sekmesinde karşılaştırıp uygulayın.
6. **Ardışık inişi koşun.** Çevrim süresi ve su sıcaklığı sınırlar içinde mi?
7. **Donanımı seçin.** Zarfın altındaki "en büyük değerler" tablosundan motor torku, gücü,
   akımı, fren torku ve halat gerilimini alın. Bir pay ekleyerek donanımı seçin.
8. **Kaydedin.** "JSON indir" ile tasarımı saklayın.

---

## 12. Sık sorulan sorular

**Sayılar gerçek mi?**
Hayır. Açık kaynaklarda anlatılan mimariden kurulmuş bir model; bütün parametreler varsayım.
Sonuçları "bu değişiklik neyi, ne yönde, kabaca ne kadar etkiler" diye okuyun.

**Neden bazen hiçbir şey değişmiyor gibi görünüyor?**
Kapalı çevrim kontrol küçük değişiklikleri telafi eder (örneğin plaka ayarı). Etkiyi görmek için
zarfa ya da grafiklere bakın.

**"Turuncu" ile "kırmızı" farkı nedir?**
Kırmızı: güvenlik sorunu (kaçış aşıldı, uçak durmadı). Turuncu: güvenli durdu ama kalite
ölçütlerinden biri (hız izleme, g, kanca, gerilim) aşıldı.

**v1 tezgâhı nedir?**
Sağ üstteki bağlantıdaki eski tezgâh ([/simulator.html](https://aag.aydinozturk.com/simulator.html)).
Tek tamburlu daha basit bir model kullanır ve **yazılım zamanlamasına** odaklanır: görev süreleri,
gecikme, paket kaybı ve watchdog. Donanım boyutlandırmak için bu kılavuzdaki tasarım tezgâhını
kullanın.

**Sayfa yavaşladı.**
Zarf ve hız çizelgesi yüzlerce yakalama koşar, birkaç saniye sürer. Aynı çalışmayı yeniden
başlatırsanız eskisi durur ve baştan başlar.

**Çalışma sonucu tasarımımı değiştirdikten sonra da geçerli mi?**
Hayır. Her çalışma, başlattığınız andaki tasarımla koşar. Ayar değiştirdiyseniz çalışmayı
yeniden başlatın.

---

## 13. Sözlük

| Terim | Anlamı |
|---|---|
| AAG | Advanced Arresting Gear — elektrik motorlu yeni nesil yakalama sistemi |
| Pandant halatı | Güvertede enine gerilen, kancanın takıldığı halat |
| İskele / sancak | Geminin sol / sağ tarafı |
| Tambur, mil | Halatın sarıldığı silindir ve onu taşıyan dönen şaft |
| Su türbini (water twister) | Tamburla dönüp suyu çalkalayan, enerjiyi ısıya çeviren fren |
| Plaka | Su türbininin gücünü ayarlayan kapak (0,25 = az, 1 = tam) |
| Angajman | Kancanın halata takılması |
| Angajman desteği (α) | Motorun yakalamanın başında tamburu döndürerek uçağa yardım etmesi |
| Kaçış (runout) | Uçağın kancayı taktıktan sonra durana kadar aldığı yol |
| Hedef kaçış | Kontrolcünün uçağı durdurmayı planladığı mesafe |
| g | Yavaşlamanın yer çekimine oranı; 3 g = vücut ağırlığının 3 katı kuvvet |
| kN | Kilonewton; 1000 kN ≈ 100 ton kuvvet |
| kN·m | Tork (dönme kuvveti) birimi |
| AEC | Ana kontrolcü: motoru ve türbini süren bilgisayar |
| BSC | Yedek kontrolcü: ana kontrolcü çökerse devralır, mekanik freni sürer |
| PCS | Motorları süren güç dönüştürme sistemi (inverterler) |
| Inverter | Motoru süren güç elektroniği |
| DC bara | Motorların ve kondansatörlerin bağlı olduğu doğru akım hattı |
| Enerji boşaltma (kıyıcı) | Fazla elektrik enerjisini dirençte yakan devre |
| v₀ kestirimi | Uçağın temas hızının tamburun dönüşünden tahmin edilmesi |
| RMS | Ortalama izleme hatası: gerçek hız ile istenen hız arasındaki ortalama fark |
| Zarf | Sistemin çalıştığı ağırlık × hız aralığı |
| Çevrim süresi | Bir yakalamadan sonra sistemin yeni uçağa hazır olma süresi |
| WTC | Su türbini kontrolcüsü: plakayı yakalamadan önce ayarlar |

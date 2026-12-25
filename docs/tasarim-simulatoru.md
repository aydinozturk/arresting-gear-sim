# Tasarım simülatörü (`aagsim/`)

`aag/` paketi bir yazılım sorusu soruyordu: *gerçek zamanlı davranışın hangi özellikleri
önemli?* `aagsim/` başka bir soru soruyor: **kendi yakalama sistemimi tasarlarken hangi
parametre neyi kırar, hangi donanımı ne büyüklükte seçmeliyim?**

Bunun için model, Mk-15 AAG'nin açık kaynaklarda tarif edilen mimarisine yaklaştırıldı:
iki ayrı mil (iskele/sancak), su türbini plakası, mekanik fren ve bunu süren yedek
kontrolcü (BSC), enkoderden hız/kaçıklık kestirimi, angajman desteği, geri sarma ve
çevrim süresi. Eski model (`aag/`), canlı tezgâh ve site **dokunulmadan** duruyor.

> **Bu sayılar gerçek AAG değerleri değildir.** [`aagsim/params.py`](../aagsim/params.py)
> içindeki her sayı bir varsayım. Modeli, kendi sisteminiz için parametre seçip
> *göreli* etkileri görmek için kullanın.

---

## Hızlı başlangıç

```bash
python3 -m aagsim arrest                                  # nominal: 22 t, 65 m/s
python3 -m aagsim arrest --mass 12000 --speed 64 --offset 3
python3 -m aagsim arrest --fault pcs_loss_time=0.3        # PCS kaybı, fren devrede
python3 -m aagsim arrest --set brake.t_max=150000 --fault pcs_loss_time=0.3
python3 -m aagsim envelope                                # 40 noktalık zarf (~30 s)
python3 -m aagsim faults                                  # 36 koşuluk arıza matrisi
python3 -m aagsim recovery                                # 28 uçak / 45 s aralık
python3 -m aagsim faultsweep --kind pcs --mass 10000 --speed 80   # arızayı her anda dene
python3 -m aagsim arrest --set sched.runout_mode=interp  # hıza göre sürekli hedef kaçış
python3 -m unittest tests.test_aagsim -v                  # 19 doğrulama testi (~15 s)
```

Bağımlılık yok: yalnızca Python 3 standart kütüphanesi.

## Tarayıcıda: tasarım tezgâhı

Aynı model tarayıcıda da çalışıyor: **[aag.aydinozturk.com](https://aag.aydinozturk.com)**
(çevrimdışı: [`ui/tasarim.html`](../ui/tasarim.html), tek dosya). Soldaki ayarlar tasarım
nesnesinin alanlarına doğrudan bağlı; her değişiklikte yakalama yeniden hesaplanıyor
(~30–50 ms). Sayfanın altında zarf (160 yakalama), arıza matrisi ve ardışık iniş tarayıcıda
koşuyor. "JSON indir" ile aldığınız dosya Python'la aynı biçimde: `--design` ile komut satırında
koşabilir, `designs/` altındaki dosyaları sayfaya yükleyebilirsiniz.

JS motoru ([`ui/aagsim.js`](../ui/aagsim.js)) Python'a karşı sayı sayı doğrulanıyor:

```bash
python3 ui/aagsim_fixtures.py && node ui/verify_aagsim.mjs   # 26 durum + ardışık iniş + tarama yamaları, 1710 sayı
python3 ui/build.py                                          # ui/tasarim.html'i yeniden üretir
```

İki dil arasındaki tek bilinçli fark rastgele sayı üreteci: Python Mersenne Twister, JS
mulberry32 kullanıyor. Varsayılan ayarlarda bu hiçbir sonucu değiştirmiyor (görev yürütme
süreleri taban adımdan kısa, bağlantılar gecikmesiz); `cycle.comm_fault_prob > 0` ile ardışık
inişte iletişim hatalarının hangi uçağa düştüğü iki dilde farklı olur.

## Kendi tasarımınızı girmek

```bash
python3 -m aagsim design > designs/benim.json    # bütün parametreler, düzenleyin
python3 -m aagsim envelope --design designs/benim.json
```

JSON **kısmi** olabilir: yalnızca değiştirdiğiniz alanları yazın, gerisi varsayılan kalır.
[`designs/ornek-hafif-kose.json`](../designs/ornek-hafif-kose.json) üç satırlık bir örnek.
Tek bir değeri denemek için JSON'a da gerek yok: `--set grup.alan=değer`
(ör. `--set motor.t_max=180000`, `--set 'sched.assist_by_weight=[1,0.9,0.7,0.3]'`;
köşeli parantezli değerleri zsh için tırnak içine alın). Taraf adları `port` / `stbd`;
yanlış yazılmış bir değer hata verir, sessizce yok sayılmaz.

Parametre grupları:

| grup | ne | örnek alanlar |
|---|---|---|
| `ac` | uçak | `mass`, `entry_speed`, `offset` (+iskele), `thrust`, `thrust_cut_time` |
| `deck` | güverte | `half_span` (makara–merkez hattı) |
| `cable` | halat + şok sönümleyici (taraf başına) | `k_cable`, `k_shock`, `c_shock_ref`, `w_ref` |
| `shaft` | mil + tambur (taraf başına) | `radius`, `inertia`, `friction` |
| `twister` | su türbini (taraf başına) | `k_max`, `plate_min`, `plate_rate`, `water_mass`, `t_max`, `cooling_tau` |
| `motor` | motor (taraf başına) | `kt`, `i_max`, `t_max`, `ripple_amp` |
| `brake` | mekanik fren (taraf başına) | `t_max`, `tau` |
| `pcs` | güç sistemi | `shared` (ortak/ayrık bara), `v_nom`, `v_max`, `c_bank`, `r_chop` |
| `sched` | Aircraft Settings File karşılığı | `weight_edges`, `speed_edges`, `runout_by_speed`, `kp`, `ki`, `plate_by_weight`, `assist_by_weight` |
| `ctrl` | kontrol yazılımı | görev periyotları, `inner_mode` (`bandwidth`/`detailed`), `estimator` (`encoder`/`oracle`), `x_engage`, `x_snap`, `lateral` (`equal`/`null`), `brake_routing`, `decel_cap`, `twister_detect` |
| `faults` | arıza enjeksiyonu | `pcs_loss_time`, `motor_fail_time/side`, `twister_fail_time/side`, `aec_fail_time`, `brake_fail_side`, `weight_est_error` |
| `limits` | kabul ölçütleri | `peak_g`, `peak_hook_load`, `max_runout`, `track_rms`, `peak_tension`, `v_bus_max` |
| `cycle` | geri sarma / çevrim | `retract_speed`, `retract_plate`, `hook_release`, `ready_checks`, `comm_fault_prob`, `requirement` |

---

## Mimari ve AAG karşılıkları

```
uçak (m, v, kaçıklık y0) ── iki pandant kolu, ayrı geometri l_p=√(x²+(B−y0)²), l_s=√(x²+(B+y0)²)
   ├─ iskele: halat ─ şok sönümleyici ─ mil (J) ─┬─ su türbini  k·plaka·k(T)·ω|ω|
   │                                             ├─ motor       (PCS'ten, ortak veya ayrık bara)
   │                                             └─ fren        (birinci derece gecikmeli)
   └─ sancak: aynısı
```

| AAG bileşeni (kaynak) | `aagsim` karşılığı | dosya |
|---|---|---|
| iki ayrı mil/tambur, iki türbin, iki motor | taraf başına 12 durum (31 durumlu RK4) | `plant.py` |
| WTC: plaka uçak tipine göre önceden ayarlanır | `sched.plate_by_weight`, `twister.plate_rate` | `plant.py`, `cycle.py` |
| AEC: enkoder hızı + Aircraft Settings File → inverter | `task_aec` + `sched` çizelgesi | `control.py` |
| BSC: freni sürer, AEC'nin tüm işlevlerini yedekler | `task_bsc` (sıcak yedek), AEC kalp atışı kesilince devralır | `control.py` |
| PCS: HV DC bara, enerji boşaltma | iki bara, çoper, `pcs.shared` | `plant.py` |
| GA patenti [0027]: düşük enerjili yakalamada motorun mili hızlandırması | angajman desteği `−α·J·ω̇` (`sched.assist_by_weight`) | `control.py` |
| ESL patenti: yörünge üreteci, tork yönlendirme motor önce/fazlası frene | `ctrl.brake_routing` | `control.py` |
| SAR 2022: çevrim süresi 35 s eşiği, yarıda kalan geri sarmalar | `cycle.requirement`, `cycle.comm_fault_prob` | `cycle.py` |
| 28 uçak / 21 dk | `recovery --n 28 --interval 45` | `cycle.py` |

Görev zamanlaması ve gecikmeli hatlar eski modelden (`aag/rt.py`) gelen yaklaşımla
sürüyor: supervisor 100 Hz, trajectory 500 Hz, AEC ve BSC 1 kHz, ayrıntılı modda iç akım
çevrimi 10 kHz.

### Kestirim: neden iki aşamalı

Enkoder tamburu ölçer, uçağı değil. Angajmanın ilk metrelerinde halat ve şok sönümleyici
gerilirken tambur uçağın gerisinde kalır, sonra yetişmek için onu geçer. İlk denemede tek
anlık hız örneği 65 m/s'lik uçağı **71 m/s** okudu ve nominal yakalama düştü
(4,9 g, 1149 kN kanca yükü). Şimdiki çözüm:

1. Mil tork dengesinden halat gerilimi kestirilir
   (`T·r = J·ω̇ + T_türbin + T_motor + T_sürtünme + T_fren`), halat esnemesi ve bir
   şok sönümleyici gözlemcisiyle boşaltım düzeltilir.
2. **x = 6 m**: düzeltilmiş konumun pencere eğiminden geçici hız, kontrol başlar.
3. **x = 18 m**: eğim + kancanın o ana kadar yaptığı işin geri hesabı
   (`v0² = v² + 2W/m`) ile kesin hız; çizelge bin'i buna göre seçilir.

Sonuç, zarfın 40 noktasında: kaçıklık hatası en çok 0,33 m; hız hatası 36 noktada
0,5 m/s'nin altında, 12 t / 68 m/s / 3 m'de 0,7 m/s, **76 m/s'de hafif uçakta 1,5–2,2 m/s**
(yüksek tahmin). Testlerde sınır 1 m/s ve 0,5 m.

Gözlemci halat, şok sönümleyici ve mil parametrelerini **birebir doğru** biliyor; gerçek
sistemde bu parametrelerin belirsizliği kestirimi bozacaktır. `ctrl.estimator="oracle"`
gerçek değerleri vererek kestirimin payını ayırmanıza yarar.

---

## Temel tasarımın sonuçları (`designs/baseline.json`)

### Nominal yakalama

22 t, 65 m/s: kaçış 97,6 m · 3,05 g · kanca 751 kN · hız izleme RMS 2,13 m/s · **GEÇTİ**.
Enerji dengesi hatası %0,0000. Eski modelle (97,7 m · 3,29 g · 804 kN) aynı çalışma noktası.
Tepe g'deki düşüşün bir kısmı angajman desteğinden, bir kısmı iki aşamalı kestirim ve
yavaşlama tavanından geliyor (destek kapalıyken 3,15 g).

### Zarf — 30/40 nokta geçiyor ([`out/aagsim/envelope.txt`](../out/aagsim/envelope.txt))

| kütle \ hız | 52 | 60 | 68 | 76 |
|---|---|---|---|---|
| 8 t | 67,8 / 2,96 ✗ | 84,0 / 3,12 ✗ | 99,0 / 3,35 ✗ | 104,2 / 3,85 ✗ |
| 12 t | 67,3 / 3,02 | 83,4 / 3,01 | 98,4 / 3,23 | 102,9 / 3,92 ✗ |
| 16 t | 66,8 / 3,10 | 82,9 / 3,12 | 97,8 / 3,28 | 101,9 / 3,90 |
| 20 t | 66,7 / 3,15 | 82,8 / 3,22 | 97,7 / 3,35 | 101,9 / 3,90 |
| 24 t | 66,9 / 3,25 | 83,0 / 3,24 | 97,8 / 3,37 | 101,9 / 4,00 |

(kaçıklık 0; hücre: kaçış m / tepe g; ✗ = KALDI.) 3 m kaçıklıkta tablo neredeyse aynı;
farklar: 8 t / 52 geçiyor, 24 t / 60 RMS 3,15 ile kalıyor. Başarısızlıklar tek bir
köşede toplanıyor: **hafif ve hızlı uçak.**

- **8 t, her hızda:** hız izleme RMS 3,03–3,36 m/s, sınır 3,0. Bu bin'de plaka 0,4 ve
  destek α 0,9; su türbini hafif uçağı profilden fazla yavaşlatıyor. AAG'nin sahada
  yaşadığı hafif uçak sorununun bu modeldeki karşılığı.
- **8–12 t, 76 m/s:** hız çizelgesi 72 m/s'de bitiyor (hedef kaçış 101 m) ve hız kestirimi
  burada 1,5–2,2 m/s yüksek. 16–24 t aynı hızda geçiyor, yani bu saf bir boyutlandırma
  sorunu değil; hafif uçakta yüksek hız, kestirim ve çizelge birlikte.
- **24 t / 60 m/s / 3 m:** RMS 3,15, sınırda.

### Bir tasarım iterasyonu örneği: hafif köşe

[`designs/ornek-hafif-kose.json`](../designs/ornek-hafif-kose.json) yalnızca çizelgeyi
değiştiriyor: ağırlık sınırları 10/14/18 t, hafif bin'de plaka 0,25 ve destek α = 1,0.
Sonuç **37/40** ([`out/aagsim/envelope-hafif-kose.txt`](../out/aagsim/envelope-hafif-kose.txt)):
8 t köşesi kapanıyor, 24 t / 60 m/s RMS'i 2,90'dan 2,54'e iniyor, nominal değişmiyor.
Kalan üç nokta 8–12 t / 76 m/s.

Ayrı ayrı denendiğinde plakayı düşürmek tek başına yetmiyor (8 t / 68: 3,29 → 3,33);
işi yapan angajman desteği (3,29 → 2,86). Bu, gözden geçirmedeki deneyin sonucuyla aynı.

### Arıza matrisi — 19/36 ([`out/aagsim/faults.txt`](../out/aagsim/faults.txt))

| arıza | 22 t / 65 | 12 t / 62 | 16 t / 68 / 3 m | 24 t / 60 |
|---|---|---|---|---|
| yok | ✓ | ✓ | ✓ | ✓ |
| PCS kaybı 0,3 s | RMS 4,22 (99,3 m'de duruyor) | ✓ | ✓ | ✓ |
| PCS kaybı 1,2 s | ✓ | RMS 3,94 | RMS 3,02 | RMS 3,51 |
| iskele motoru 0,3 s | ✓ | ✓ | ✓ | ✓ |
| iskele türbini 0,3 s, **tanınıyor** | ✓ | ✓ | ✓ | RMS 3,24 |
| iskele türbini 0,3 s, **tanınmıyor** | 141,3 m ✗ | RMS 6,05 | 105,0 m ✗ | RMS 5,18 |
| AEC çökmesi → BSC | ✓ | ✓ | ✓ | ✓ |
| iskele freni yok + PCS 0,3 s | 113,8 m ✗ | 109,3 m ✗ | 118,6 m ✗ | RMS 9,45 |
| ağırlık −4000 kg | RMS 4,69 | RMS 10,73 (96,7 m) | 106,1 m ✗ | RMS 4,43 |

("RMS x" = yalnızca hız izleme ölçütü kaldı; "m ✗" = kaçış 103 m'yi aştı.)

Okuma:

- **Fren, PCS kaybını hayatta kalınır kılıyor.** Eski modelde PCS kaybı koşulsuz
  "uçak durmuyor"du (20 s'de 409 m). Burada her durumda uçak 100 m içinde duruyor;
  kalan ihlaller hız izleme kalitesinde. Fren olmadan aynı arıza 100 m'yi 20 m'den
  fazla aşıyor (test `test_pcs_loss_brake_stops`).
- **Türbin arızasının tanınması güvenlik açısından kritik.** "Tanınıyor" satırında
  kontrolcü arızayı 20 ms içinde öğreniyor ve kalan kapasiteyi (`twister_fail_frac`)
  **tam olarak** biliyor; bu iyimser bir varsayım. Arıza tanınmazsa kontrolcü o taraftaki
  türbinin frenlediğini sanıyor ve 22 t'da kaçış 141 m'ye çıkıyor. Türbin su basıncı / plaka
  konumu izlemesi ve buna bağlı tork yeniden dağıtımı ayrı bir gereksinim olmalı.
  Kendiniz denemek için: `--fault twister_fail_time=0.3 --set ctrl.twister_detect=false`.
- **Tek fren + PCS kaybı** birlikte tasarımın sınırı. Taraf başına 250 kN·m frenle tek
  taraf yetmiyor: frenler ya simetrik boyutlandırılmalı ya da tek frenle durdurma ayrı
  bir gereksinim olarak yazılmalı.
- **Ağırlık düşük tahmini** hâlâ en tehlikeli yazılım girdisi: 4000 kg hata 16 t'da
  kaçışı 106 m'ye, 12 t'da RMS'i 10,7'ye çıkarıyor. Eski modeldeki bulgu iki milli
  modelde de duruyor.
- **AEC çökmesi** BSC'nin devralmasıyla hiçbir durumda sonucu değiştirmiyor
  (sıcak yedek varsayımıyla; soğuk yedekte bu sonuç farklı olabilir).

### Ardışık iniş — 28 uçak, 45 s aralık ([`out/aagsim/recovery.txt`](../out/aagsim/recovery.txt))

Hepsi geçiyor. Çevrim süresi en çok 29,5 s, ortalama 26,7 s (eşik 35 s). Su sıcaklığı
30 °C'den 53 °C'ye çıkıyor (sınır 90 °C). Çevrimin en büyük kalemi geri sarma
(13–16 s, 6 m/s'de); ikinci kalem kanca bırakma/plaka hareketi.

Duyarlılık örneği: %15 iletişim hatası olasılığı (her hata 8 s yeniden deneme), 600 kg su
ve 40 s aralıkla en uzun çevrim **37,4 s**'ye çıkıyor (eşik aşılıyor), su sıcaklığı
**89,8 °C**'ye varıyor:

```bash
python3 -m aagsim recovery --set cycle.comm_fault_prob=0.15 --set twister.water_mass=600 --interval 40
```

SAR 2022'deki 40 s ölçülen / 35 s eşik açığının bu modelde iletişim hatası ve yarıda kalan
geri sarmalarla açıklanabildiğini gösteriyor; kanıt değil.

### Arıza anı — aynı arıza, her an ([`out/aagsim/faultsweep-pcs.txt`](../out/aagsim/faultsweep-pcs.txt))

Arıza matrisi arızayı sabit anlarda (0,3 s, 1,2 s) dener; en kötü an başka yerde olabilir.
`faultsweep` aynı arızayı 0–2,6 s arasında 50 ms adımla dener (tezgâhta "Arıza anı" sekmesi).
10 t / 80 m/s'de PCS kaybı:

| arıza anı | tepe g | kanca yükü |
|---|---|---|
| arızasız | 4,27 | 513 kN |
| t = 0 (temas anı) | **8,89** | 966 kN |
| t = 0,3 s (matristeki nokta) | 4,59 | — |

Mekanizma: ilk ~15 m'de motor tamburu tam negatif torkla (−220 kN·m) *döndürüyor*; tambur
ataletini uçak yerine motor karşılıyor (angajman desteği). Fren ve su türbini yalnızca enerji
yutabilir, tamburu döndüremez; bu yüzden BSC/fren yedeği bu pencerede etkisiz. AEC çökmesi de
aynı: t = 0'da 8,6 g, t ≥ 0,4 s'de zararsız. Bu tasarımda mil ataletini 600'den 300 kg·m²'ye
indirmek aynı arızada 10 t / 80'i 4,5 g'ye, 8 t / 70'i 3,7 g'ye indiriyor; motoru iki inverter
kanalına bölüp birini kaybetmek tek başına yetmiyor (6,25 g).

```bash
python3 -m aagsim faultsweep --kind pcs --mass 10000 --speed 80
python3 -m aagsim faultsweep --kind pcs --mass 10000 --speed 80 --set shaft.inertia=300
```

Ariza türleri: `pcs`, `aec`, `motor`, `twister`, `twister_hidden` (tanınmayan türbin arızası),
`pcs_nobrake`. Taramada tasarımdaki diğer zamanlı arızalar temizlenir.

### Hız sınırı uçurumu ve sürekli hız çizelgesi

Varsayılan çizelgede hedef kaçış hız sınıfı içinde sabit (`sched.runout_mode = "bins"`):
56 ve 64 m/s sınırlarında hedef 15 m sıçrıyor. 20 t'da gerçek hız 64,04 m/s iken kestirim
63,98 çıkıyor → sınıf 1, hedef 82 m, **3,55 g**; 64,10 m/s'de kestirim 64,04 → sınıf 2,
hedef 97 m, **2,98 g**. Kestirimdeki 6 cm/s fark 0,57 g fark yaratıyor; sınırın hemen
altındaki *daha yavaş* uçak daha sert durduruluyor (56 m/s sınırında 0,80 g).

`sched.runout_mode = "interp"` hedefi sınıf merkezleri (52, 60, 68, 76 m/s) arasında doğrusal
ara değerle verir; 0,25 m/s adımlı taramada en büyük sıçrama 0,03 g. Ağırlık sınıflarında
böyle bir uçurum yok (< 0,3 m): ağırlık sınıfı yalnızca türbin/motor paylaşımını seçiyor ve
kapalı çevrim düzeltiyor; hız sınıfı ise hedefin kendisini seçiyor. Geriye uyumluluk için
varsayılan `bins` bırakıldı; kendi tasarımınızda `interp` önerilir. Tezgâhta "Hız çizelgesi"
sekmesi iki biçimi geçerli ağırlıkta karşılaştırır.

### Boyutlandırma (temel tasarım, zarf boyunca en büyük değerler)

| büyüklük | değer | nerede |
|---|---|---|
| motor torku | 220 kN·m (sınırda) | 16 t / 76 m/s ve 8 t / 52 m/s |
| motor gücü, motorlama (destek) | 25,1 MW | 8 t / 76 m/s / 3 m |
| motor gücü, rejeneratif | 12,4 MW | 24 t / 76 m/s / 3 m |
| fren torku (arızasız) | 106 kN·m | 24 t / 76 m/s / 3 m |
| su türbini torku | 315 kN·m | 24 t / 76 m/s / 3 m |
| su türbini enerjisi (taraf) | 31,4 MJ | 20 t / 76 m/s / 3 m |
| mil hızı | 1129 rpm | 8 t / 76 m/s / 3 m |
| enerji boşaltma gücü | 16,9 MW | 24 t / 68 m/s |
| enerji boşaltma enerjisi | 15,5 MJ | 24 t / 52 m/s |
| halat gerilimi (taraf) | 878 kN | 24 t / 76 m/s / 3 m |
| DC bara tepe | 7119 V | 24 t / 68 m/s |
| halat boşaltımı (taraf) | 92,8 m | 8 t / 76 m/s / 3 m |

Motor torku zarfın iki ucunda da limitte. Angajman desteği motoru frenleme kadar
motorlamada da limite götürüyor: motorlama gücü (25 MW) rejeneratif gücün iki katı.
PCS'nin iki yönlü güç kapasitesi bu sayıya göre seçilmeli.

---

## Doğrulama

`python3 -m unittest tests.test_aagsim -v` → 12 test, ~10 s:

- enerji dengesi %1 içinde (merkez, kaçıklıklı + PCS arızalı), elektrik dengesi %2 içinde
- taban adım yarıya inince metrikler %1'den az değişiyor
- aynı sonuç ayrı süreçlerde, farklı `PYTHONHASHSEED` ile
- **eski modelle eşdeğerlik:** simetrik iki milli plant, sabit akımda eski tek tamburlu
  plantla aynı uçak hareketini veriyor (fark < 0,05). Eşleme: eski tambur iki tarafın
  toplam boşaltımını sarar, bu yüzden taraf başına J, f, kt iki katı, türbin k dört katı,
  halat/sönümleyici iki katı, taraf akımı eskinin yarısı.
- hız ve kaçıklık kestirimi (üç durum)
- PCS kaybında fren durduruyor, fren yoksa durduramıyor; AEC çökünce BSC devralıyor
- JSON gidiş-dönüş ve kısmi JSON

Eski öz-kontroller (`python3 tests/selfcheck.py`) de hâlâ geçiyor.

## Modelin yapmadıkları

- **Kanca halat üzerinde kaymıyor**; uçağın yanal hareketi ve sapması yok. Kaçıklık
  geometriyi değiştiriyor, yanal kuvvet yalnızca raporlanıyor.
- Türbin arızası varsayılan olarak 20 ms'de tanınıyor ve kalan kapasite tam biliniyor
  (`ctrl.twister_detect=false` ile kapatılır). Motor ve PCS arızaları da aynı gecikmeyle
  tanınıyor.
- BSC **sıcak yedek**: AEC ile aynı ölçümleri sürekli izliyor, devralma 20 ms. Soğuk
  yedek veya ayrı sensör seti modellenmedi.
- Fren birinci derece gecikmeli tork kaynağı; aşınma, ısınma ve sürtünme katsayısı
  değişimi yok.
- Su türbini ısınması toplu kütle; plaka hareketi doğrusal hızda.
- Geri sarma ve çevrim süresi **analitik** (simülasyon değil).
- ESL patentindeki algoritmalar (LQG/LTR, negatif dizi akım kontrolü) sahada kullanıldığı
  doğrulanmamış kaynaklardan; burada yalnızca tork yönlendirme fikri alındı.
- Site artık bu modeli (tasarım tezgâhı) açıyor; eski gerçek zamanlı yazılım tezgâhı `/simulator.html` adresinde duruyor.

## Dosyalar

| yol | içerik |
|---|---|
| [`aagsim/params.py`](../aagsim/params.py) | bütün parametreler (dataclass), JSON yükle/yaz, `with_()` |
| [`aagsim/plant.py`](../aagsim/plant.py) | iki milli fizik, 31 durum, RK4 |
| [`aagsim/rt.py`](../aagsim/rt.py) | sensörler, gecikmeli hatlar, görev zamanlayıcı |
| [`aagsim/control.py`](../aagsim/control.py) | supervisor, trajectory, AEC, BSC, iç çevrim; kestirim, çizelge, tork yönlendirme |
| [`aagsim/sim.py`](../aagsim/sim.py) | tek yakalama: metrikler, boyutlandırma, enerji muhasebesi, arıza enjeksiyonu |
| [`aagsim/study.py`](../aagsim/study.py) | zarf, boyutlandırma, arıza matrisi |
| [`aagsim/cycle.py`](../aagsim/cycle.py) | geri sarma, çevrim süresi, ardışık iniş ve ısınma |
| [`aagsim/__main__.py`](../aagsim/__main__.py) | komut satırı |
| [`designs/`](../designs) | `baseline.json` (tam), `ornek-hafif-kose.json` (kısmi) |
| [`out/aagsim/`](../out/aagsim) | bu dokümandaki tabloların kaynakları |
| [`tests/test_aagsim.py`](../tests/test_aagsim.py) | doğrulama testleri |
| [`ui/aagsim.js`](../ui/aagsim.js) | tarayıcı motoru (Python'un portu) |
| [`ui/tasarim-app.html`](../ui/tasarim-app.html) | tasarım tezgâhı arayüzü; `ui/build.py` → `ui/tasarim.html` |
| [`ui/aagsim_fixtures.py`](../ui/aagsim_fixtures.py), [`ui/verify_aagsim.mjs`](../ui/verify_aagsim.mjs) | JS ↔ Python doğrulaması |

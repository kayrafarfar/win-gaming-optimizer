# Windows & Oyun Performans Optimizasyon Aracı v1.0.0

[English Documentation (README.md)](README.md)

**Uygulama sürümü: 1.0.0**

Harici bağımlılık gerektirmeyen Windows masaüstü uygulaması ve CLI, **8 kategoride 61 Windows 10/11 performans, gecikme, ağ ve oyun ayarını** denetler. Bir denetim, mutlaka uygulanabilir bir optimizasyon değildir: yalnızca seçilebilir olarak işaretlenen ve mevcut sistemde geçerli olan satırlarda geri alınabilir değişiklik bulunur; uygulanabilir ayar sayısı sisteme göre değişir. Temel donanım bilgilerini algılar, etkisi belirsiz veya donanıma bağlı ayarları değiştirmeden bilgi olarak gösterir.

## Özellikler

- **Harici Kütüphane Gerektirmez:** Yalnızca Python standart kütüphanesini kullanır.
- **Otomatik Dil Algılama:** Windows sistem diline göre otomatik **Türkçe** veya **İngilizce** açılır (`--lang tr` / `--lang en` ile zorlanabilir).
- **8 Kategoride 61 Denetim:** Bunlar tanılama kontrolleridir; yalnızca o anki sistemde uygulanabilir ve açıkça seçilen satırlar değiştirilebilir. Uygulanabilir değişiklik sayısı daha azdır ve sisteme göre değişir.
  1. **Ekran ve GPU:** MUX/dGPU durumu, ekran yenileme hızları, HAGS, birleşik Pencere İçi Oyun / VRR tercihleri, MPO durumu, oyun/tarayıcı yüksek performans GPU ataması, TEMP ve shader önbelleği boyutu (yalnızca ölçüm; dosya silinmez).
  2. **Güç ve İşlemci Yönetimi:** Güç planı, İşlemci Min/Max durumu, Core Parking, Turbo Boost, Soğutma İlkesi, USB Seçmeli Askıya Alma, `Win32PrioritySeparation`, Power Throttling, Sistem Tepkiselliği.
  3. **Oyun ve Multimedya Önceliği:** Arka plan GameDVR kaydı, Xbox Game Bar yakalama katmanı, Tam Ekran İyileştirmeleri, MMCSS GPU/CPU/SFIO öncelikleri.
  4. **Fare, Klavye ve Giriş Gecikmesi:** Fare ivmesi durumu, Fare/Klavye veri kuyruğu boyutu, Yapışkan/Filtre/Geçiş tuşları kısayolları, Global Zamanlayıcı Çözünürlüğü istek durumu (`0.5ms/1ms`), Dynamic Tick açılış yapılandırması.
  5. **Ağ ve Çevrimiçi Gecikme:** Nagle ile ilişkili kayıt değerleri (`TcpAckFrequency` / `TCPNoDelay`), `NetworkThrottlingIndex`, Teslim İyileştirme P2P modu, Wi-Fi güç tasarrufu modu, Negatif DNS Önbelleği, EEE ayarları.
  6. **Depolama, Bellek ve Dosya Sistemi:** `SysMain` (Superfetch), NTFS Son Erişim damgası, NTFS 8.3 kısa dosya adları, NTFS bellek havuzu, Hızlı Başlatma, Akıllı Depolama, Hazırda Bekletme (`hiberfil.sys`) durumu.
  7. **Masaüstü ve Görsel Efektler:** Saydamlık efektleri, En İyi Performans modu, Pencere animasyonları, Görev Çubuğu Araçları (Widgets), Menü açılış gecikmesi.
  8. **Arka Plan, Telemetri ve Güvenlik:** Arka plan UWP uygulama ayarı, `DiagTrack`, `dmwappushservice`, `WerSvc`, `WSearch` başlangıç türü ve mevcut çalışma durumu, Reklam Kimliği, VBS / Bellek Bütünlüğü (FACEIT/Valorant uyarılı).
- **Donanıma duyarlı raporlama:** CPU, GPU, RAM ve Windows sürümünü gösterir; CS2 çalıştırılabilir dosyasını Steam kitaplıklarında arar.
- **Yerelleştirmeden bağımsız güç denetimi:** Etkin güç planı GUID'lerini ve priz değerlerini yerelleştirilmiş `powercfg` çıktısını ayrıştırmak yerine Windows Power Profile API'siyle okur. Kayıt defteri okuma hataları, bulunmayan değerler ve gerçek değerler ayrı raporlanır.
- **Geri alınabilir değişiklikler:** Önceki kayıt defteri değerleri `%LOCALAPPDATA%\WinOptimizer\changes.json` dosyasına kaydedilir. Geri alma öncesinde mevcut değerin hâlâ aracın uyguladığı değer olduğu doğrulanır.
- **Hizmet raporlaması:** Başlangıç türü, o anki çalışma durumundan ayrı gösterilir; hizmet sorgusu başarısız olursa durum bilinmiyor olarak kalır.
- **Önbellek raporlaması:** TEMP ve shader önbelleği satırları yalnızca klasör boyutunu ölçer; dosya temizlemez veya silmez.
- **Otomatik başlangıç yok:** Yönetici yetkili görev oluşturmaz ve oturum açılışında ayarları sessizce yeniden uygulamaz. Başlatıcı yönetici izni istemez.
- **Temkinli varsayılanlar:** Güç sınırları, çekirdek park etme, USB askıya alma, MMCSS, Nagle/TCP, DNS, zamanlayıcı, güvenlik, servis ve dosya sistemi ayarları etkileri senaryoya bağlı, belirsiz veya riskli olduğu için yalnızca bilgi olarak gösterilir.
- **Profiller:** Varsayılan, Dengeli, Oyun, Rekabetçi Oyun ve CS2 profilleri geri alınabilir ayarları önceden seçer. Uygula'ya basılmadan değişiklik yapılmaz; zamanlayıcı, ağ, CPU veya güvenlik ayarları zorlanmaz.
- **Performans karşılaştırması:** Önce/sonra CPU ve bellek yükü ölçülür. Ortalama FPS ve ortalama/P95 frametime için PresentMon veya CapFrameX CSV dosyaları içe aktarılır; uygulama kare verisi uydurmaz.
- **Modern GUI ve CLI:** `run.bat` GUI'yi açar; `run.bat cli` veya `python win_optimizer.py` komut satırı tarayıcısını açar.
- **İsteğe bağlı tek dosya EXE:** Derleme bağımlılığını kurup `build_exe.bat` çalıştırarak `dist\WinGamingOptimizer.exe` oluşturun.
- **Sürüm bilgisi:** `1.0.0` sürümü GUI ve CLI başlıklarında gösterilir ve EXE'nin Windows dosya özelliklerine eklenir.
- **GPU rehberi:** Dizüstü bilgisayarlara yönelik oyun bazlı öneriler için [profiles/GPU_Ayarlari_Rehberi.md](profiles/GPU_Ayarlari_Rehberi.md) dosyasına bakın. Sürücü ayarları otomatik değiştirilmez.

## Hızlı Başlangıç

1. **GUI:** `run.bat` dosyasına çift tıklayın.
2. **CLI:** Komutu çalıştırın:
   ```bash
   python win_optimizer.py
   ```
   Sürümü görmek için `python win_optimizer.py --version` komutunu kullanın.
3. **İsteğe bağlı EXE:** Windows'ta `requirements-build.txt` bağımlılığını kurup `build_exe.bat` çalıştırın.

### Profiller

- **Varsayılan:** Değişiklik seçmez.
- **Dengeli:** Arka plan GameDVR kaydını kapatmayı seçer.
- **Oyun:** Birleşik, isteğe bağlı Pencere İçi Oyun / VRR tercihini, algılanan CS2 yüksek performans GPU tercihini ve arka plan yakalama kapatma seçeneklerini seçer.
- **Rekabetçi Oyun:** CS2 yüksek performans GPU tercihi ve yakalama kapatma seçeneklerini seçer; kanıtlanmamış ağ/zamanlayıcı ayarlarını uygulamaz.
- **CS2:** Yalnızca algılanan CS2 yüksek performans GPU tercihini seçer.

Bunlar FPS artışı garantisi değil, kolaylık profilleridir. Pencere İçi Oyun / VRR etkileri GPU, ekran, sürücü ve oyuna bağlıdır; iki bayrak aynı kayıt defteri değerini paylaşır ve yalnızca açıkça seçildiğinde birlikte uygulanır. Seçilen ayarları gözden geçirip ayrıca uygulayın.

### Performans karşılaştırması

Bir profili uygulamadan önce ve sonra 5 saniyelik sistem ölçümü alın. FPS/frametime için her iki çalıştırmadan eşleşen PresentMon/CapFrameX CSV dosyalarını içe aktarın. CSV'de `Application` ve `MsBetweenDisplayChange` veya `MsBetweenPresents` gibi desteklenen kare süresi sütunu bulunmalıdır. Anlamlı kıyas için aynı oyun sahnesini, ayarları ve ölçüm süresini kullanın.

### Seçim Komutları

Tarama tamamlandıktan sonra:
- `s` — Mevcut geri alınabilir ayarların tümünü uygular.
- `n` — Hiçbir değişiklik yapmadan çıkar.
- `3, 6, 17-20` — Sadece belirttiğiniz numaraları veya aralıkları uygular.
- `u` — Önceki değişiklikleri görüntüler ve birini veya tümünü geri alır.

## Güvenlik ve Geri Alma

- **Başlangıç davranışı:** Ayarlar oturum açılışında otomatik uygulanmaz; değişiklikler kullanıcının açık seçimini gerektirir.
- Geri alma yalnızca bu aracın izin listesinde bulunan kayıt defteri değerlerini kapsar. Silinen dosya/paketleri veya başka uygulamaların sonradan yaptığı değişiklikleri geri alamaz.
- VBS / Bellek Bütünlüğü korumalarını, ayrı ve iyi anlaşılmış bir nedeniniz yoksa açık tutun. Hile koruma yazılımlarıyla uyumluluk bu ayarlara bağlı olabilir.
- CPU ve bellek ölçümleri tüm sistemin yükünü gösterir, oyuna özel performansı değil. FPS/frametime sonuçları yalnızca içe aktarılan ölçüm dosyalarından gelir.

## Lisans

MIT Lisansı — ayrıntılar için [LICENSE](LICENSE) dosyasına bakın.

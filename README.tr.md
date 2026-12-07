# Windows & Oyun Performans Optimizasyon Aracı

[English Documentation (README.md)](README.md)

Harici bağımlılık gerektirmeyen Windows masaüstü uygulaması ve CLI, **8 kategoride 61 Windows 10/11 performans, gecikme, ağ ve oyun ayarını** tarar. Temel donanım bilgilerini algılar; etkisi belirsiz veya donanıma bağlı ayarları değiştirmeden bilgi olarak gösterir. Profiller, seçerek uygulama ve geri alınabilir kayıt defteri değişiklikleri sunar.

## Özellikler

- **Harici Kütüphane Gerektirmez:** Yalnızca Python standart kütüphanesini kullanır.
- **Otomatik Dil Algılama:** Windows sistem diline göre otomatik **Türkçe** veya **İngilizce** açılır (`--lang tr` / `--lang en` ile zorlanabilir).
- **8 Kategoride 61 Ayar Kontrolü:**
  1. **Ekran ve GPU:** MUX/dGPU durumu, Yenileme Hızı, HAGS, birleşik Pencere İçi Oyun / VRR tercihleri, MPO durumu, oyun/tarayıcı yüksek performans GPU ataması, TEMP & Shader önbellek temizliği.
  2. **Güç ve İşlemci Yönetimi:** Güç planı, İşlemci Min/Max durumu, Core Parking, Turbo Boost, Soğutma İlkesi, USB Seçmeli Askıya Alma, `Win32PrioritySeparation`, Power Throttling, Sistem Tepkiselliği.
  3. **Oyun ve Multimedya Önceliği:** Arka plan GameDVR kaydı, Xbox Game Bar yakalama katmanı, Tam Ekran İyileştirmeleri, MMCSS GPU/CPU/SFIO öncelikleri.
  4. **Fare, Klavye ve Giriş Gecikmesi:** 1:1 Raw Fare (ivme kapatma), Fare/Klavye veri kuyruğu boyutu, Yapışkan/Filtre/Geçiş tuşları kısayolları, Global Zamanlayıcı Çözünürlüğü (`0.5ms/1ms`), Dynamic Tick kapatma.
  5. **Ağ ve Çevrimiçi Gecikme:** Nagle Algoritması (`TcpAckFrequency` / `TCPNoDelay`), `NetworkThrottlingIndex`, Teslim İyileştirme P2P kapatma, Wi-Fi güç tasarrufu kapatma, Negatif DNS Önbelleği, EEE.
  6. **Depolama, Bellek ve Dosya Sistemi:** `SysMain` (Superfetch), NTFS Son Erişim damgası, NTFS 8.3 kısa dosya adları, NTFS bellek havuzu, Hızlı Başlatma, Akıllı Depolama, Hazırda Bekletme (`hiberfil.sys`).
  7. **Masaüstü ve Görsel Efektler:** Saydamlık efektleri, En İyi Performans modu, Pencere animasyonları, Görev Çubuğu Araçları (Widgets), Menü açılış gecikmesi.
  8. **Arka Plan, Telemetri ve Güvenlik:** Arka plan UWP uygulamaları, `DiagTrack`, `dmwappushservice`, `WerSvc`, `WSearch`, Reklam Kimliği, VBS / Bellek Bütünlüğü (FACEIT/Valorant uyarılı).
- **Donanıma duyarlı raporlama:** CPU, GPU, RAM ve Windows sürümünü gösterir; CS2 çalıştırılabilir dosyasını Steam kitaplıklarında arar.
- **Yerelleştirmeden bağımsız güç denetimi:** Etkin güç planı GUID'lerini ve priz değerlerini yerelleştirilmiş `powercfg` çıktısını ayrıştırmak yerine Windows Power Profile API'siyle okur. Kayıt defteri okuma hataları, bulunmayan değerler ve gerçek değerler ayrı raporlanır.
- **Geri alınabilir değişiklikler:** Önceki kayıt defteri değerleri `%LOCALAPPDATA%\WinOptimizer\changes.json` dosyasına kaydedilir. Geri alma öncesinde mevcut değerin hâlâ aracın uyguladığı değer olduğu doğrulanır.
- **Otomatik başlangıç yok:** Yönetici yetkili görev oluşturmaz ve oturum açılışında ayarları sessizce yeniden uygulamaz. Başlatıcı yönetici izni istemez.
- **Temkinli varsayılanlar:** Güç sınırları, çekirdek park etme, USB askıya alma, MMCSS, Nagle/TCP, DNS, zamanlayıcı, güvenlik, servis ve dosya sistemi ayarları etkileri senaryoya bağlı, belirsiz veya riskli olduğu için yalnızca bilgi olarak gösterilir.
- **Profiller:** Varsayılan, Dengeli, Oyun, Rekabetçi Oyun ve CS2 profilleri geri alınabilir ayarları önceden seçer. Uygula'ya basılmadan değişiklik yapılmaz; zamanlayıcı, ağ, CPU veya güvenlik ayarları zorlanmaz.
- **Performans karşılaştırması:** Önce/sonra CPU ve bellek yükü ölçülür. Ortalama FPS ve ortalama/P95 frametime için PresentMon veya CapFrameX CSV dosyaları içe aktarılır; uygulama kare verisi uydurmaz.
- **Modern GUI ve CLI:** `run.bat` GUI'yi açar; `run.bat cli` veya `python win_optimizer.py` komut satırı tarayıcısını açar.
- **İsteğe bağlı tek dosya EXE:** Derleme bağımlılığını kurup `build_exe.bat` çalıştırarak `dist\WinGamingOptimizer.exe` oluşturun.
- **GPU rehberi:** Dizüstü bilgisayarlara yönelik oyun bazlı öneriler için [profiles/GPU_Ayarlari_Rehberi.md](profiles/GPU_Ayarlari_Rehberi.md) dosyasına bakın. Sürücü ayarları otomatik değiştirilmez.

## Hızlı Başlangıç

1. **GUI:** `run.bat` dosyasına çift tıklayın.
2. **CLI:** Komutu çalıştırın:
   ```bash
   python win_optimizer.py
   ```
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
- `3-6-17` veya `3, 6, 17-20` — Sadece belirttiğiniz numaraları veya aralıkları uygular.
- `u` — Önceki değişiklikleri görüntüler ve birini veya tümünü geri alır.

## Güvenlik ve Geri Alma

- **Başlangıç görevi:** Güncel sürümler `WinOptimizer_Persist` görevini oluşturmaz veya yeniden oluşturmaz ve ayarları sessizce tekrar uygulamaz. Eski sürümden kalan görev otomatik kaldırılmaz; varsa Windows Görev Zamanlayıcı'da inceleyip kaldırın.
- Geri alma yalnızca bu aracın değiştirdiği kayıt defteri değerlerini kapsar. Eski PowerShell betikleriyle yapılan işlemleri, silinen dosya/paketleri veya başka uygulamaların sonradan yaptığı değişiklikleri geri alamaz.
- VBS / Bellek Bütünlüğü korumalarını, ayrı ve iyi anlaşılmış bir nedeniniz yoksa açık tutun. Hile koruma yazılımlarıyla uyumluluk bu ayarlara bağlı olabilir.
- Sağlanan eski PowerShell betikleri doğrudan çalıştırılmaz veya kopyalanmaz; yedeksiz güç, servis, ağ ve temizlik değişiklikleri yapıyorlardı. Yalnızca GPU rehberi ve CS2 kitaplık algılama yaklaşımı uyarlandı.
- CPU ve bellek ölçümleri tüm sistemin yükünü gösterir, oyuna özel performansı değil. FPS/frametime sonuçları yalnızca içe aktarılan ölçüm dosyalarından gelir.

## Lisans

MIT Lisansı — ayrıntılar için [LICENSE](LICENSE) dosyasına bakın.

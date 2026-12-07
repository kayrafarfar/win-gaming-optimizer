# Windows & Oyun Performans Optimizasyon Aracı

[English Documentation (README.md)](README.md)

Herhangi bir harici kütüphane gerektirmeyen, tek dosyalık Python CLI aracıdır. **8 kategoride 61 Windows 10/11 performans, gecikme, ağ ve oyun ayarını** tarar; hepsini tek seferde veya numara seçerek uygulamanızı sağlar, işlem öncesi otomatik Kayıt Defteri yedeği alır ve yeniden başlatmalarda ayarların sıfırlanmasını önler.

## Özellikler

- **Harici Kütüphane Gerektirmez:** Yalnızca Python standart kütüphanesini kullanır.
- **Otomatik Dil Algılama:** Windows sistem diline göre otomatik **Türkçe** veya **İngilizce** açılır (`--lang tr` / `--lang en` ile zorlanabilir).
- **8 Kategoride 61 Performans Kontrolü:**
  1. **Ekran ve GPU:** MUX/dGPU durumu, Yenileme Hızı, HAGS, Pencere İçi Oyun Optimizasyonu, VRR, MPO tarayıcı takılma düzeltmesi, oyun/tarayıcı yüksek performans GPU ataması, TEMP & Shader önbellek temizliği.
  2. **Güç ve İşlemci Yönetimi:** Güç planı, İşlemci Min/Max durumu, Core Parking, Turbo Boost, Soğutma İlkesi, USB Seçmeli Askıya Alma, `Win32PrioritySeparation`, Power Throttling, Sistem Tepkiselliği.
  3. **Oyun ve Multimedya Önceliği:** Arka plan GameDVR kaydı, Xbox Game Bar yakalama katmanı, Tam Ekran İyileştirmeleri, MMCSS GPU/CPU/SFIO öncelikleri.
  4. **Fare, Klavye ve Giriş Gecikmesi:** 1:1 Raw Fare (ivme kapatma), Fare/Klavye veri kuyruğu boyutu, Yapışkan/Filtre/Geçiş tuşları kısayolları, Global Zamanlayıcı Çözünürlüğü (`0.5ms/1ms`), Dynamic Tick kapatma.
  5. **Ağ ve Çevrimiçi Gecikme:** Nagle Algoritması (`TcpAckFrequency` / `TCPNoDelay`), `NetworkThrottlingIndex`, Teslim İyileştirme P2P kapatma, Wi-Fi güç tasarrufu kapatma, Negatif DNS Önbelleği, EEE.
  6. **Depolama, Bellek ve Dosya Sistemi:** `SysMain` (Superfetch), NTFS Son Erişim damgası, NTFS 8.3 kısa dosya adları, NTFS bellek havuzu, Hızlı Başlatma, Akıllı Depolama, Hazırda Bekletme (`hiberfil.sys`).
  7. **Masaüstü ve Görsel Efektler:** Saydamlık efektleri, En İyi Performans modu, Pencere animasyonları, Görev Çubuğu Araçları (Widgets), Menü açılış gecikmesi.
  8. **Arka Plan, Telemetri ve Güvenlik:** Arka plan UWP uygulamaları, `DiagTrack`, `dmwappushservice`, `WerSvc`, `WSearch`, Reklam Kimliği, VBS / Bellek Bütünlüğü (FACEIT/Valorant uyarılı).
- **Yedekleme ve Açılış Koruması:** Değişiklik öncesi masaüstüne `.reg` yedeği kaydeder ve bilgisayar açılışında seçili ayarları sessizce koruyan `WinOptimizer_Persist` görevini oluşturur.

## Hızlı Başlangıç

1. **Yöntem A (Tek Tık):** `run.bat` dosyasına çift tıklayın — otomatik olarak Yönetici izni isteyip aracı başlatır.
2. **Yöntem B (Terminal):** CMD veya PowerShell'i **Yönetici olarak** açıp çalıştırın:
   ```bash
   python win_optimizer.py
   ```

### Seçim Komutları

Tarama tamamlandıktan sonra:
- `y` — Düzeltilebilir `[!]` tüm ayarları uygular ve açılış korumasını aktif eder.
- `n` — Hiçbir değişiklik yapmadan çıkar.
- `3-6-17` veya `3, 6, 17-20` — Sadece belirttiğiniz numaraları veya aralıkları uygular.
- `r` — Açılışta otomatik koruma görevini (`WinOptimizer_Persist`) kaldırır.

## Lisans

MIT Lisansı — ayrıntılar için [LICENSE](LICENSE) dosyasına bakın.

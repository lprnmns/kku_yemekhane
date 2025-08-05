# KKÜ Yemekhane Menü Botu

Bu bot, Kırıkkale Üniversitesi Sağlık Kültür ve Spor Dairesi Başkanlığı (SKS) web sitesindeki yemekhane menüsünü otomatik olarak kontrol eder ve her sabah saat 8'de günün menüsünü e-posta ile gönderir.

## Özellikler

- SKS web sitesinden aylık menü görselini otomatik olarak indirir
- Günün tarihine göre o günün menüsünü tespit eder
- Her sabah saat 8'de menüyü e-posta ile gönderir
- Arka planda çalışabilir (headless mode)

## Kurulum

1. Gerekli paketleri yükleyin:
   ```
   pip install -r yemekhane_requirements.txt
   ```

2. `kku_yemekhane_mail.py` dosyasını açın ve aşağıdaki bilgileri doldurun:
   ```python
   EMAIL_ADDRESS = "your_email@gmail.com"  # E-posta adresiniz
   EMAIL_PASSWORD = "your_password"  # E-posta şifreniz
   RECIPIENT_EMAIL = "recipient@example.com"  # Alıcı e-posta adresi
   SMTP_SERVER = "smtp.gmail.com"  # E-posta sağlayıcınıza göre değiştirin
   SMTP_PORT = 587  # E-posta sağlayıcınıza göre değiştirin
   ```

   **Not**: Gmail kullanıyorsanız, "Daha az güvenli uygulama erişimi"ni açmanız veya uygulama şifresi oluşturmanız gerekebilir. Detaylı bilgi için [Google Hesap Güvenliği](https://myaccount.google.com/security) sayfasını ziyaret edin.

## Kullanım

1. Botu başlatın:
   ```
   python kku_yemekhane_mail.py
   ```

2. Test etmek için (hemen çalıştırmak için):
   ```
   python kku_yemekhane_mail.py --test
   ```

3. Bot, her gün sabah saat 8'de çalışacak ve menüyü e-posta ile gönderecektir.

## Otomatik Başlatma

### Windows'ta Otomatik Başlatma

1. Bir `.bat` dosyası oluşturun:
   ```batch
   @echo off
   cd C:\path\to\script\folder
   python kku_yemekhane_mail.py
   ```

2. Bu `.bat` dosyasını Windows Başlangıç klasörüne ekleyin:
   - `Win + R` tuşlarına basın
   - `shell:startup` yazın ve Enter'a basın
   - `.bat` dosyasını bu klasöre kopyalayın

### Linux'ta Otomatik Başlatma (Cron ile)

1. Crontab'ı düzenleyin:
   ```
   crontab -e
   ```

2. Aşağıdaki satırı ekleyin (bilgisayar açıldığında çalıştırmak için):
   ```
   @reboot python /path/to/kku_yemekhane_mail.py
   ```

## Sorun Giderme

- **Web Sitesine Erişim Hatası**: Üniversite web sitesinin erişilebilir olduğundan emin olun.
- **E-posta Gönderme Hatası**: E-posta bilgilerinizin doğru olduğundan ve e-posta sağlayıcınızın SMTP ayarlarının doğru yapılandırıldığından emin olun.
- **Selenium Hatası**: Chrome tarayıcısının ve ChromeDriver'ın güncel olduğundan emin olun.

## Log Dosyası

Bot, çalışması sırasında `yemekhane_bot.log` dosyasına log kaydı tutar. Herhangi bir sorun yaşarsanız, bu dosyayı kontrol edin.

## Lisans

Bu proje MIT lisansı altında lisanslanmıştır.

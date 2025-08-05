#!/usr/bin/env python
# -*- coding: utf-8 -*-

import os
import sys
import getpass
import subprocess
import platform

def clear_screen():
    """Clear the terminal screen."""
    os.system('cls' if platform.system() == 'Windows' else 'clear')

def install_requirements():
    """Install required packages."""
    print("Gerekli paketler yükleniyor...")
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "yemekhane_requirements.txt"])
        print("Paketler başarıyla yüklendi.")
        return True
    except subprocess.CalledProcessError:
        print("Paketlerin yüklenmesi sırasında bir hata oluştu.")
        return False

def update_config():
    """Update the configuration in the script."""
    print("\nE-posta ayarlarını yapılandırma:")
    
    email = input("E-posta adresiniz: ")
    password = getpass.getpass("E-posta şifreniz: ")
    recipient = input("Alıcı e-posta adresi: ")
    
    smtp_server = input("SMTP sunucusu [smtp.gmail.com]: ") or "smtp.gmail.com"
    smtp_port = input("SMTP port [587]: ") or "587"
    
    # Read the script file
    with open("kku_yemekhane_mail.py", "r", encoding="utf-8") as f:
        content = f.read()
    
    # Update the configuration
    content = content.replace('EMAIL_ADDRESS = ""', f'EMAIL_ADDRESS = "{email}"')
    content = content.replace('EMAIL_PASSWORD = ""', f'EMAIL_PASSWORD = "{password}"')
    content = content.replace('RECIPIENT_EMAIL = ""', f'RECIPIENT_EMAIL = "{recipient}"')
    content = content.replace('SMTP_SERVER = "smtp.gmail.com"', f'SMTP_SERVER = "{smtp_server}"')
    content = content.replace('SMTP_PORT = 587', f'SMTP_PORT = {smtp_port}')
    
    # Write the updated content back to the file
    with open("kku_yemekhane_mail.py", "w", encoding="utf-8") as f:
        f.write(content)
    
    print("\nAyarlar başarıyla güncellendi.")
    
    if smtp_server == "smtp.gmail.com":
        print("\nÖNEMLİ: Gmail kullanıyorsanız, 'Daha az güvenli uygulama erişimi'ni açmanız veya")
        print("uygulama şifresi oluşturmanız gerekebilir. Detaylı bilgi için:")
        print("https://myaccount.google.com/security")

def create_startup_script():
    """Create a startup script based on the operating system."""
    system = platform.system()
    
    if system == "Windows":
        script_path = os.path.abspath("kku_yemekhane_mail.py")
        bat_content = f"""@echo off
cd /d {os.path.dirname(script_path)}
python "{script_path}"
"""
        with open("start_yemekhane_bot.bat", "w") as f:
            f.write(bat_content)
        
        print("\nWindows başlangıç betiği oluşturuldu: start_yemekhane_bot.bat")
        print("Bu dosyayı Windows başlangıç klasörüne ekleyebilirsiniz:")
        print("1. Win + R tuşlarına basın")
        print("2. shell:startup yazın ve Enter'a basın")
        print("3. start_yemekhane_bot.bat dosyasını bu klasöre kopyalayın")
    
    elif system == "Linux":
        script_path = os.path.abspath("kku_yemekhane_mail.py")
        sh_content = f"""#!/bin/bash
cd {os.path.dirname(script_path)}
python3 "{script_path}"
"""
        with open("start_yemekhane_bot.sh", "w") as f:
            f.write(sh_content)
        
        # Make the script executable
        os.chmod("start_yemekhane_bot.sh", 0o755)
        
        print("\nLinux başlangıç betiği oluşturuldu: start_yemekhane_bot.sh")
        print("Crontab'a eklemek için:")
        print("1. crontab -e komutunu çalıştırın")
        print(f"2. @reboot {os.path.abspath('start_yemekhane_bot.sh')} satırını ekleyin")
    
    else:
        print("\nİşletim sisteminiz için otomatik başlangıç betiği oluşturulamadı.")
        print("Lütfen YEMEKHANE_README.md dosyasındaki talimatları takip edin.")

def test_script():
    """Test the script by running it once."""
    print("\nBetik test ediliyor...")
    try:
        subprocess.run([sys.executable, "kku_yemekhane_mail.py", "--test"])
        return True
    except Exception as e:
        print(f"Test sırasında bir hata oluştu: {e}")
        return False

def main():
    """Main function."""
    clear_screen()
    print("=== KKÜ Yemekhane Menü Botu Kurulum Sihirbazı ===\n")
    
    # Install requirements
    if not install_requirements():
        input("\nDevam etmek için Enter tuşuna basın...")
        return
    
    # Update configuration
    update_config()
    
    # Create startup script
    create_startup_script()
    
    # Ask to test the script
    test_now = input("\nBetiği şimdi test etmek ister misiniz? (e/h): ").lower()
    if test_now == 'e':
        test_script()
    
    print("\nKurulum tamamlandı!")
    print("Daha fazla bilgi için YEMEKHANE_README.md dosyasını okuyun.")
    input("\nÇıkmak için Enter tuşuna basın...")

if __name__ == "__main__":
    main()

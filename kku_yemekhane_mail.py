#!/usr/bin/env python
# -*- coding: utf-8 -*-

import os
import sys
import time
import datetime
import requests
import smtplib
import logging
import schedule
import tempfile
import re
import pytesseract
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.image import MIMEImage
from bs4 import BeautifulSoup
from io import BytesIO
from PIL import Image
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
import cv2, numpy as np
from PIL import ImageDraw, ImageFont, ImageEnhance, ImageFilter


# Tesseract OCR yolunu ayarla (Windows için)
if os.name == 'nt':
    pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("yemekhane_bot.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Configuration
YEMEKHANE_URL = "https://sks.kku.edu.tr/Idari/Sayfa/Index?Sayfa=Yemek%20Listesi"
EMAIL_ADDRESS = "manasalperen@gmail.com"  # Fill in your email address
EMAIL_PASSWORD = "kxog bawf ndtj ahgg"  # Fill in your email password
RECIPIENT_EMAIL = "manasalperen@gmail.com"  # Fill in recipient email address
SMTP_SERVER = "smtp.gmail.com"  # Change according to your email provider
SMTP_PORT = 587  # Change according to your email provider

def setup_driver():
    """Set up and return a configured Chrome WebDriver."""
    try:
        chrome_options = Options()
        chrome_options.add_argument("--headless")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--disable-gpu")
        chrome_options.add_argument("--window-size=1920,1080")

        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=chrome_options)
        return driver
    except Exception as e:
        logger.error(f"Error setting up Chrome driver: {e}")
        return None

def get_menu_image_url():
    """Get the URL of the monthly menu image from the website."""
    try:
        driver = setup_driver()
        if not driver:
            return None

        logger.info("Accessing the cafeteria website...")
        driver.get(YEMEKHANE_URL)

        # Wait for the page to load
        WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.TAG_NAME, "img"))
        )

        # Get the page source and parse with BeautifulSoup
        soup = BeautifulSoup(driver.page_source, 'html.parser')

        # First, try to find the menu in a more specific way
        # Look for content area or main section
        content_areas = soup.find_all(['div', 'section', 'article'],
                                     class_=lambda c: c and ('content' in c.lower() or
                                                           'main' in c.lower() or
                                                           'yemek' in c.lower() or
                                                           'menu' in c.lower()))

        # Try to find links to PDF or image files that might contain the menu
        menu_links = []
        for area in content_areas:
            links = area.find_all('a', href=lambda h: h and (h.endswith('.pdf') or
                                                           h.endswith('.jpg') or
                                                           h.endswith('.png') or
                                                           h.endswith('.jpeg')))
            menu_links.extend(links)

        # Check if we found any potential menu links
        for link in menu_links:
            href = link.get('href', '')
            if 'yemek' in href.lower() or 'menu' in href.lower() or 'liste' in href.lower():
                # Make sure the URL is absolute
                if not href.startswith(('http://', 'https://')):
                    if href.startswith('/'):
                        base_url = '/'.join(YEMEKHANE_URL.split('/')[:3])
                        href = base_url + href
                    else:
                        href = YEMEKHANE_URL.rsplit('/', 1)[0] + '/' + href

                logger.info(f"Found menu link: {href}")
                driver.quit()
                return href

        # If we didn't find links, look for images in the content areas
        menu_image_url = None
        for area in content_areas:
            images = area.find_all('img')
            for img in images:
                src = img.get('src', '')
                alt = img.get('alt', '').lower()

                # Check if the image might be the menu
                if ('yemek' in src.lower() or 'menu' in src.lower() or 'liste' in src.lower() or
                    'yemek' in alt or 'menu' in alt or 'liste' in alt):
                    menu_image_url = src
                    break

            if menu_image_url:
                break

        # If we still didn't find the menu, try to look at all images on the page
        if not menu_image_url:
            # Look for all images
            all_images = soup.find_all('img')

            # First, check for images with relevant keywords in src or alt
            for img in all_images:
                src = img.get('src', '')
                alt = img.get('alt', '').lower()

                if ('yemek' in src.lower() or 'menu' in src.lower() or 'liste' in src.lower() or
                    'yemek' in alt or 'menu' in alt or 'liste' in alt):
                    menu_image_url = src
                    break

            # If still not found, try to find the largest image that's not a logo or icon
            if not menu_image_url:
                # Filter out small images and logos
                large_images = []
                for img in all_images:
                    src = img.get('src', '')
                    width = img.get('width', '0')
                    height = img.get('height', '0')

                    # Skip obvious logos and icons
                    if 'logo' in src.lower() or 'icon' in src.lower():
                        continue

                    # Try to get image dimensions
                    try:
                        width = int(width) if width.isdigit() else 0
                        height = int(height) if height.isdigit() else 0
                    except (ValueError, AttributeError):
                        width, height = 0, 0

                    # Only consider images with some size information or with file extensions
                    if (width > 100 and height > 100) or any(ext in src.lower() for ext in ['.jpg', '.jpeg', '.png', '.gif']):
                        large_images.append((img, width, height, src))

                # Sort by size (if available) or by filename length (longer filenames might be more specific)
                large_images.sort(key=lambda x: (x[1] * x[2] if x[1] * x[2] > 0 else 0, len(x[3])), reverse=True)

                if large_images:
                    menu_image_url = large_images[0][3]

        # If we still didn't find anything, try to take a screenshot of the main content
        if not menu_image_url:
            logger.info("Could not find menu image, taking screenshot of the page")
            screenshot_path = os.path.join(tempfile.gettempdir(), "yemekhane_page.png")
            driver.save_screenshot(screenshot_path)
            driver.quit()
            return screenshot_path

        # Make sure the URL is absolute
        if menu_image_url and not menu_image_url.startswith(('http://', 'https://')):
            if menu_image_url.startswith('/'):
                base_url = '/'.join(YEMEKHANE_URL.split('/')[:3])
                menu_image_url = base_url + menu_image_url
            else:
                menu_image_url = YEMEKHANE_URL.rsplit('/', 1)[0] + '/' + menu_image_url

        driver.quit()
        logger.info(f"Found menu image URL: {menu_image_url}")
        return menu_image_url

    except Exception as e:
        logger.error(f"Error getting menu image URL: {e}")
        if 'driver' in locals() and driver:
            driver.quit()
        return None

def download_image(url):
    """Download an image from a URL and return it as a PIL Image object."""
    try:
        # Check if the URL is actually a local file path (for screenshots)
        if os.path.isfile(url):
            logger.info(f"Loading image from local file: {url}")
            return Image.open(url)

        logger.info(f"Downloading image from {url}")
        response = requests.get(url)
        response.raise_for_status()
        return Image.open(BytesIO(response.content))
    except Exception as e:
        logger.error(f"Error downloading image: {e}")
        return None

def extract_daily_menu(image, date=None):
    """
    Aylık menü görselinden önce tablo bölgesini tespit edip orada
    hücre segmentasyonu yapar. Eğer patlarsa, fallback olarak orijinali döner.
    """
    if date is None:
        date = datetime.datetime.now()
    day = date.day
    turkish_weekdays = {
        "Monday": "Pazartesi", "Tuesday": "Salı", "Wednesday": "Çarşamba",
        "Thursday": "Perşembe","Friday": "Cuma", "Saturday": "Cumartesi","Sunday": "Pazar"
    }
    weekday = turkish_weekdays[date.strftime("%A")]
    date_str = date.strftime("%d.%m.%Y")

    # Temel yollar
    tmp             = tempfile.gettempdir()
    original_path   = f"{tmp}/menu_full_{date_str}.png"
    daily_menu_path = f"{tmp}/menu_cell_{date_str}.png"
    formatted_path  = f"{tmp}/menu_formatted_{date_str}.png"
    image.save(original_path)

    # Pillow -> OpenCV
    cv_img = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)

    def segment_cells(img):
        """Verilen BGR img üzerinde hücre segmentasyonu döner: [(x,y,w,h),...]"""
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        thr  = cv2.adaptiveThreshold(~gray, 255, cv2.ADAPTIVE_THRESH_MEAN_C,
                                     cv2.THRESH_BINARY, 15, -2)
        # satır çizgileri
        rp   = np.mean(thr, axis=1)
        rowl = np.where(rp < np.percentile(rp,10))[0]
        groups, lines = [], []
        for r in rowl:
            if not groups or r-groups[-1][-1]>1: groups.append([r])
            else: groups[-1].append(r)
        for g in groups: lines.append(int(np.mean(g)))
        if len(lines)<2: return []
        mrow = int(np.median(np.diff(sorted(lines))))
        # sütun çizgileri
        cp   = np.mean(thr, axis=0)
        coll = np.where(cp < np.percentile(cp,10))[0]
        groups=[]; cols=[]
        for c in coll:
            if not groups or c-groups[-1][-1]>1: groups.append([c])
            else: groups[-1].append(c)
        for g in groups: cols.append(int(np.mean(g)))
        if len(cols)<2: return []
        mcol = int(np.median(np.diff(sorted(cols))))
        # kernel
        hk = cv2.getStructuringElement(cv2.MORPH_RECT,(max(1,mcol//2),1))
        vk = cv2.getStructuringElement(cv2.MORPH_RECT,(1,max(1,mrow//2)))
        horiz = cv2.dilate(cv2.erode(thr, hk), hk)
        vert  = cv2.dilate(cv2.erode(thr, vk), vk)
        mask  = cv2.add(horiz, vert)
        cnts,_ = cv2.findContours(mask,cv2.RETR_TREE,cv2.CHAIN_APPROX_SIMPLE)
        cells=[]
        for cnt in cnts:
            x,y,w,h = cv2.boundingRect(cnt)
            if w>mcol*0.5 and h>mrow*0.5:
                cells.append((x,y,w,h))
        return sorted(cells, key=lambda b:(b[1],b[0]))

    # 1) Önce tüm resimde dene
    cells = segment_cells(cv_img)

    # 2) Eğer hücre sayısı < day ise, tablo bölgesini tekrar tespit et
    if len(cells) < day:
        # Büyük çizgiler maskesi
        gray = cv2.cvtColor(cv_img, cv2.COLOR_BGR2GRAY)
        thr  = cv2.adaptiveThreshold(~gray,255,cv2.ADAPTIVE_THRESH_MEAN_C,
                                     cv2.THRESH_BINARY,15,-2)
        hk = cv2.getStructuringElement(cv2.MORPH_RECT,(50,1))
        vk = cv2.getStructuringElement(cv2.MORPH_RECT,(1,50))
        mask = cv2.add(cv2.dilate(cv2.erode(thr,hk),hk),
                       cv2.dilate(cv2.erode(thr,vk),vk))
        cnts,_ = cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
        # Alanına göre en büyük contour’u al, tablo olabilir
        cnts = sorted(cnts, key=lambda c:cv2.contourArea(c), reverse=True)
        for cnt in cnts:
            x,y,w,h = cv2.boundingRect(cnt)
            if w>cv_img.shape[1]*0.5 and h>cv_img.shape[0]*0.3:
                table_roi = cv_img[y:y+h, x:x+w]
                # segmenteyi ROI üzerinde tekrar yap
                roi_cells = segment_cells(table_roi)
                if len(roi_cells) >= day:
                    # Koordinatları global resme çevir
                    cells = [ (x+cx, y+cy, cw, ch) for cx,cy,cw,ch in roi_cells ]
                break

    # 3) Son hal ile hücre denetle
    if len(cells) < day:
        # hâlâ bulamadıysa fallback
        return {
            'menu_text': f"{day}. gün için hücre bulunamadı.",
            'original_image': image,
            'original_path': original_path
        }

    # 4) Crop & OCR
    x,y,w,h = cells[day-1]
    cell_img = cv_img[y:y+h, x:x+w]
    cell_pil = Image.fromarray(cv2.cvtColor(cell_img, cv2.COLOR_BGR2RGB))
    text     = pytesseract.image_to_string(cell_pil, lang='tur').strip()
    cell_pil.save(daily_menu_path)

    # 5) Biçimlendirilmiş görsel
    header = f"KKÜ Yemekhane Menüsü - {weekday}, {date_str}"
    lines  = [l for l in text.split("\n") if l.strip()]
    menu_lines = [header, "="*len(header), ""] + lines
    try:
        font = ImageFont.truetype("arial.ttf", 16)
    except:
        font = ImageFont.load_default()
    lh = font.getsize("hg")[1]+4
    h_img = lh*len(menu_lines)+20; w_img=800
    fmt = Image.new("RGB",(w_img,h_img),"white")
    dr  = ImageDraw.Draw(fmt)
    for i,ln in enumerate(menu_lines):
        dr.text((10,10+i*lh), ln, font=font, fill="black")
    fmt.save(formatted_path)

    return {
        'menu_text': text or "OCR ile menü alınamadı.",
        'formatted_image': fmt,
        'formatted_path': formatted_path,
        'original_image': image,
        'original_path': original_path,
        'daily_menu_image': cell_pil,
        'daily_menu_path': daily_menu_path
    }

def send_email(menu_data, date=None):
    """Send an email with the daily menu information, including both text and images."""
    if date is None:
        date = datetime.datetime.now()

    date_str = date.strftime("%d.%m.%Y")

    try:
        logger.info(f"Preparing to send email for {date_str}")

        # Create message
        msg = MIMEMultipart()
        msg['From'] = EMAIL_ADDRESS
        msg['To'] = RECIPIENT_EMAIL
        msg['Subject'] = f"KKÜ Yemekhane Menüsü - {date_str}"

        # Get menu text
        menu_text = menu_data.get('menu_text', "Menü metni çıkarılamadı.")

        # Add text content
        email_text = f"""Merhaba,

Bugünün ({date_str}) yemekhane menüsü aşağıdadır:

{menu_text}

Menü görselleri ektedir.

İyi günler dilerim.
"""
        msg.attach(MIMEText(email_text, 'plain', 'utf-8'))

        # Add the formatted image (if available)
        if menu_data.get('formatted_path'):
            with open(menu_data['formatted_path'], 'rb') as f:
                img_data = f.read()
                image = MIMEImage(img_data)
                image.add_header('Content-Disposition', 'attachment',
                                filename=f'menu_formatted_{date_str}.png')
                msg.attach(image)

        # Add the daily menu cell image (if available and different from original)
        if menu_data.get('daily_menu_path') and menu_data['daily_menu_path'] != menu_data['original_path']:
            with open(menu_data['daily_menu_path'], 'rb') as f:
                img_data = f.read()
                image = MIMEImage(img_data)
                image.add_header('Content-Disposition', 'attachment',
                                filename=f'menu_cell_{date_str}.png')
                msg.attach(image)

        # Add the original full image
        with open(menu_data['original_path'], 'rb') as f:
            img_data = f.read()
            image = MIMEImage(img_data)
            image.add_header('Content-Disposition', 'attachment',
                            filename=f'menu_full_{date_str}.png')
            msg.attach(image)

        # Connect to server and send
        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
            server.starttls()
            server.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
            server.send_message(msg)

        logger.info(f"Email sent successfully to {RECIPIENT_EMAIL}")
        return True

    except Exception as e:
        logger.error(f"Error sending email: {e}")
        return False

def daily_task():
    """Main function to run daily at 8 AM."""
    logger.info("Starting daily menu extraction task")

    # Get today's date
    today = datetime.datetime.now()

    # Get the menu image URL
    menu_url = get_menu_image_url()
    if not menu_url:
        logger.error("Could not find menu image URL")
        return

    # Download the image
    menu_image = download_image(menu_url)
    if not menu_image:
        logger.error("Could not download menu image")
        return

    # Extract today's menu
    menu_data = extract_daily_menu(menu_image, today)
    if not menu_data:
        logger.error("Could not extract daily menu")
        return

    # Send email with both text and images
    success = send_email(menu_data, today)
    if success:
        logger.info("Daily task completed successfully")
    else:
        logger.error("Failed to complete daily task")

def setup_schedule():
    """Set up the schedule for running the daily task."""
    schedule.every().day.at("08:00").do(daily_task)
    logger.info("Scheduled daily task to run at 08:00")

def run_once():
    """Run the task once for testing."""
    logger.info("Running task once for testing")
    daily_task()

def main():
    """Main function."""
    logger.info("Starting KKU Yemekhane Menu Bot")

    # Check if email configuration is set
    if not EMAIL_ADDRESS or not EMAIL_PASSWORD or not RECIPIENT_EMAIL:
        logger.error("Email configuration is not set. Please update the script with your email details.")
        sys.exit(1)

    # Parse command line arguments
    if len(sys.argv) > 1 and sys.argv[1] == "--test":
        run_once()
        return

    # Set up schedule
    setup_schedule()

    # Run continuously
    logger.info("Bot is running. Press Ctrl+C to exit.")
    try:
        while True:
            schedule.run_pending()
            time.sleep(60)  # Check every minute
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")
    except Exception as e:
        logger.error(f"Unexpected error: {e}")

if __name__ == "__main__":
    main()

import os
import time
import pandas as pd
from bs4 import BeautifulSoup

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import NoSuchElementException, TimeoutException

# ---------------------------------------------
# CONFIG
# ---------------------------------------------
FIRST_NAME = "Tetali ram"
LAST_NAME = "subba reddy"
KEYWORDS = ['Data-scientist', 'Machine-learning']
LOCATION = "Hyderabad"
MAX_DAILY_APPLY = 50

RESUME_FILE = "Tetali_Ram_Subba_Reddy_Lv_New_resume.pdf"

applied, failed = 0, 0
applied_list = {'passed': [], 'failed': []}
job_links = []

# ---------------------------------------------
# SETUP CHROME HEADLESS
# ---------------------------------------------
chrome_options = Options()
chrome_options.add_argument("--headless=new")
chrome_options.add_argument("--no-sandbox")
chrome_options.add_argument("--disable-dev-shm-usage")
chrome_options.add_argument("--disable-blink-features=AutomationControlled")

driver = webdriver.Chrome(options=chrome_options)
wait = WebDriverWait(driver, 10)

# ---------------------------------------------
# LOGIN
# ---------------------------------------------
email = "sanjureddy7747@gmail.com"
password = "Sanju@7747"

if not email or not password:
    raise SystemExit("❌ Set NAUKRI_EMAIL & NAUKRI_PASSWORD before running")

driver.get("https://www.naukri.com/nlogin/login")
wait.until(EC.presence_of_element_located((By.ID, "usernameField")))

driver.find_element(By.ID, "usernameField").send_keys(email)
driver.find_element(By.ID, "passwordField").send_keys(password)
driver.find_element(By.XPATH, "//button[contains(text(),'Login')]").click()

time.sleep(5)
print("✔ Logged in")

# ---------------------------------------------
# RESUME UPLOAD
# ---------------------------------------------
profile_url = "https://www.naukri.com/mnjuser/profile"
driver.get(profile_url)
time.sleep(5)

resume_path = os.path.abspath(RESUME_FILE)
try:
    driver.find_element(By.ID, "attachCV").send_keys(resume_path)
    print("✔ Resume uploaded")
except Exception:
    print("⚠ Resume upload skipped / already updated")

# ---------------------------------------------
# FETCH JOB LINKS BASED ON KEYWORDS
# ---------------------------------------------
for role in KEYWORDS:
    for page in range(1, 3):  # 2 pages per keyword
        if LOCATION:
            url = f"https://www.naukri.com/{role.lower().replace(' ','-')}-jobs-in-{LOCATION.lower()}-{page}"
        else:
            url = f"https://www.naukri.com/{role.lower().replace(' ','-')}-{page}"

        driver.get(url)
        time.sleep(3)

        soup = BeautifulSoup(driver.page_source, 'html.parser')
        results = soup.find(class_='list')

        if results:
            for job in results.find_all('article'):
                link = job.find('a', class_='title')
                if link:
                    job_links.append(link['href'])

print(f"🔍 Collected {len(job_links)} job links")

# ---------------------------------------------
# APPLY LOOP
# ---------------------------------------------
for link in job_links:
    if applied >= MAX_DAILY_APPLY:
        print("⛔ Daily quota reached")
        break

    driver.get(link)
    time.sleep(3)

    try:
        apply_btn = wait.until(EC.element_to_be_clickable((By.XPATH, "//button[contains(text(),'Apply')]")))
        apply_btn.click()
        time.sleep(2)

        applied += 1
        applied_list['passed'].append(link)
        print(f"✔ Applied: {link}  (Total: {applied})")

    except Exception as e:
        failed += 1
        applied_list['failed'].append(link)
        print(f"❌ Failed: {link} | {e}")

# ---------------------------------------------
# SAVE RESULT
# ---------------------------------------------
df = pd.DataFrame({k: pd.Series(v) for k, v in applied_list.items()})
df.to_csv("naukri_autoapply_results.csv", index=False)

driver.quit()
print("\n🎯 COMPLETED — CSV saved as naukri_autoapply_results.csv")

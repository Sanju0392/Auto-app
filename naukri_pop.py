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
# CONFIGURATION
# ---------------------------------------------

FIRST_NAME = "Tetali ram"
LAST_NAME = "subba reddy"

KEYWORDS = ["data scientist", "machine learning engineer", "ml engineer", "ai engineer"]
LOCATION = "Hyderabad, Telangana, India"

MAX_DAILY_APPLY = 500

RESUME_FILE = "Tetali_Ram_Subba_Reddy_Lv_New_resume.pdf"  # Must be in same folder

applied_count = 0
failed_count = 0

applied_links = {'passed': [], 'failed': []}
job_links = []


# ---------------------------------------------
# CHROME SETUP (non-headless to verify working)
# ---------------------------------------------

chrome_options = Options()
chrome_options.add_argument("--disable-blink-features=AutomationControlled")
chrome_options.add_argument("--no-sandbox")
chrome_options.add_argument("--disable-dev-shm-usage")

driver = webdriver.Chrome(options=chrome_options)
wait = WebDriverWait(driver, 25)


# ---------------------------------------------
# LOGIN TO NAUKRI
# ---------------------------------------------

email = ""
password = ""

if not email or not password:
    raise SystemExit("❌ Set NAUKRI_EMAIL and NAUKRI_PASSWORD before running this script!")

print("\n🔐 Logging in...")
driver.get("https://www.naukri.com/nlogin/login")
print("Page title:", driver.title)

try:
    username_field = wait.until(
        EC.presence_of_element_located((By.XPATH, "//*[contains(@id,'username')]"))
    )
except TimeoutException:
    raise SystemExit("❌ Login page didn't load — try again without headless mode")

username_field.send_keys(email)
driver.find_element(By.XPATH, "//*[contains(@id,'password')]").send_keys(password)
driver.find_element(By.XPATH, "//button[contains(text(),'Login')]").click()

time.sleep(5)
print("✔ Logged in!\n")


# ---------------------------------------------
# UPLOAD RESUME
# ---------------------------------------------

print("📄 Uploading resume...")
resume_path = os.path.abspath(RESUME_FILE)

driver.get("https://www.naukri.com/mnjuser/profile")
time.sleep(6)

try:
    driver.find_element(By.ID, "attachCV").send_keys(resume_path)
    print("✔ Resume uploaded!\n")
except Exception:
    print("⚠ Resume upload skipped / already up-to-date\n")


# ---------------------------------------------
# SCRAPE JOB LINKS
# ---------------------------------------------

# ---------------------------------------------
# SCRAPE JOB LINKS (FIXED)
# ---------------------------------------------

print("🔎 Collecting job links...")

job_links = set()  # avoid duplicates

# Use only city part for URL (remove commas etc.)
city = LOCATION.split(",")[0].strip().lower().replace(" ", "-")  # "hyderabad"
# If you want even safer:
city = city.replace("-", " ").strip().replace(" ", "-")  # normalize

for role in KEYWORDS:
    role_slug = role.lower().strip().replace(" ", "-")

    for page in range(1, 3):  # scrape 2 pages per keyword
        url = f"https://www.naukri.com/{role_slug}-jobs-in-{city}-{page}"
        driver.get(url)

        try:
            # Wait until at least one job title link is present
            wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "a.title")))
        except TimeoutException:
            print(f"⚠ No jobs loaded / blocked for: {url}")
            continue

        # (Optional but helpful) scroll a bit so lazy-loaded cards appear
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight/2);")
        time.sleep(1)

        soup = BeautifulSoup(driver.page_source, "html.parser")

        # Grab all job links directly (more robust than depending on container class)
        for a in soup.select("a.title"):
            href = a.get("href")
            if href and href.startswith("http"):
                job_links.add(href)

job_links = list(job_links)
print(f"📌 Total jobs found: {len(job_links)}\n")




# ---------------------------------------------
# APPLY TO JOBS
# ---------------------------------------------

print("🚀 Starting auto-apply...\n")

for link in job_links:
    if applied_count >= MAX_DAILY_APPLY:
        print("\n⛔ Daily quota reached — stopping")
        break

    driver.get(link)
    time.sleep(3)

    try:
        apply_btn = wait.until(
            EC.element_to_be_clickable((By.XPATH, "//button[contains(text(),'Apply')]"))
        )
        apply_btn.click()
        time.sleep(2)

        applied_count += 1
        applied_links['passed'].append(link)
        print(f"✔ Applied: {link} (Total: {applied_count})")

    except Exception as e:
        failed_count += 1
        applied_links['failed'].append(link)
        print(f"❌ Failed: {link} | {e}")   


# ---------------------------------------------
# SAVE REPORT
# ---------------------------------------------

print("\n💾 Saving results to CSV...")
df = pd.DataFrame({k: pd.Series(v) for k, v in applied_links.items()})
df.to_csv("naukri_autoapply_results.csv", index=False)

driver.quit()

print(f"""
🎯 COMPLETED
-------------------------------------
Applied successfully : {applied_count}
Failed               : {failed_count}
CSV saved as         : naukri_autoapply_results.csv
-------------------------------------
""")



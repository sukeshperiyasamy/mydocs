from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import pandas as pd
import time
from bs4 import BeautifulSoup

INPUT_FILE = "selected_participants_60.tsv"
OUTPUT_FILE = "selected_participants_with_details.xlsx"

# --------------------
# Setup Selenium
# --------------------
def setup_driver():
    options = Options()
    options.add_argument("--start-maximized")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
    return driver

# --------------------
# Extract details from a profile page
# --------------------
def extract_details(driver, url):
    try:
        driver.get(url)
        time.sleep(3)

        soup = BeautifulSoup(driver.page_source, "html.parser")

        # Extract ALL visible text from the page (like CTRL+A)
        # Remove script and style elements
        for script in soup(["script", "style", "noscript"]):
            script.decompose()
        
        # Get all text content
        full_text = soup.get_text(separator='\n', strip=True)
        
        # Clean up excessive whitespace
        lines = [line.strip() for line in full_text.splitlines() if line.strip()]
        full_page_content = '\n'.join(lines)

        return full_page_content

    except Exception as e:
        print(f"Error for {url}: {e}")
        return ""

# --------------------
# Main
# --------------------
def main():
    df = pd.read_csv(INPUT_FILE, sep='\t')
    driver = setup_driver()

    df["Full_Page_Content"] = ""
    df["Content_Length"] = 0

    # Open contest page and wait 60 seconds for manual login
    contest_url = "https://circuitdigest.com/contest/smart-home-and-wearables-project-contest-2025/"
    print(f"\n🔓 Opening contest page for login: {contest_url}")
    driver.get(contest_url)
    print("⏳ Waiting 60 seconds for you to log in...")
    print("Please log in now. Extraction will start automatically in 60 seconds.")
    time.sleep(60)  # 60 seconds
    print("✅ Starting extraction...\n")

    for i, row in df.iterrows():
        url = row["Profile_URL"]
        print(f"Extracting {i+1}/{len(df)} : {url}")

        full_content = extract_details(driver, url)

        df.at[i, "Full_Page_Content"] = full_content
        df.at[i, "Content_Length"] = len(full_content)

        time.sleep(1)

    df.to_excel(OUTPUT_FILE, index=False)
    print(f"\n✅ Extraction complete! Saved to {OUTPUT_FILE}")

    driver.quit()

if __name__ == "__main__":
    main()

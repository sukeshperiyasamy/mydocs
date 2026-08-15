from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
import time
import pandas as pd
from bs4 import BeautifulSoup
import random
import sys

# Setup browser with additional options for stability
options = Options()
options.add_argument("--start-maximized")
options.add_argument("--no-sandbox")
options.add_argument("--disable-dev-shm-usage")
options.add_argument("--disable-blink-features=AutomationControlled")
options.add_experimental_option("excludeSwitches", ["enable-automation"])
options.add_experimental_option('useAutomationExtension', False)

driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")

# Open main members page
members_url = "https://circuitdigest.com/contest/smart-home-and-wearables-project-contest-2025/members/"
print(f"Opening URL: {members_url}")
driver.get(members_url)
time.sleep(10)

# Debug: Check if page loaded successfully
print(f"Page title: {driver.title}")
print(f"Current URL: {driver.current_url}")

# Get all profile links - try multiple selectors
profile_links = []

# Try different possible selectors
selectors_to_try = [
    "h4.member-name a",
    ".member-name a", 
    "a[href*='/user/']",
    "a[href*='/profile/']",
    ".member a",
    ".profile-link"
]

for selector in selectors_to_try:
    profiles = driver.find_elements(By.CSS_SELECTOR, selector)
    print(f"Selector '{selector}' found {len(profiles)} elements")
    
    if len(profiles) > 0:
        for profile in profiles:
            link = profile.get_attribute("href")
            if link and link not in profile_links:
                profile_links.append(link)
        break

# Limit to first 50 profiles to avoid rate limiting
profile_links = profile_links[:50]
print(f"Processing first {len(profile_links)} profiles to avoid rate limiting")

data = []
failed_count = 0
max_failures = 10

# Visit each profile with error handling
for i, link in enumerate(profile_links):
    if failed_count >= max_failures:
        print(f"Too many failures ({failed_count}), stopping extraction")
        break
        
    try:
        print(f"Processing {i+1}/{len(profile_links)}: {link}")
        driver.get(link)
        
        # Random delay to appear more human-like
        time.sleep(random.uniform(2, 5))

        soup = BeautifulSoup(driver.page_source, "html.parser")

        # Name
        name_elem = soup.find("h1")
        name = name_elem.text.strip() if name_elem else "Not Found"

        # About section
        about_section = soup.find("div", class_="user-about")
        about = about_section.text.strip() if about_section else "Not provided"

        project_title = "Not provided"
        board = "Not provided"
        idea = "Not provided"

        # Try to extract project information
        blocks = soup.get_text("\n")

        if "Project Tilte" in blocks:  # Note: keeping original typo from website
            project_title = blocks.split("Project Tilte")[1].split("\n")[1].strip()
        elif "Project Title" in blocks:
            project_title = blocks.split("Project Title")[1].split("\n")[1].strip()

        if "Development Board" in blocks:
            board = blocks.split("Development Board")[1].split("\n")[1].strip()

        if "Project Idea" in blocks:
            idea_parts = blocks.split("Project Idea")[1].split("\n")[1:5]
            idea = " ".join([part.strip() for part in idea_parts if part.strip()])

        print(f"✓ Extracted: {name}")

        data.append({
            "Name": name,
            "Profile Link": link,
            "About": about,
            "Project Title": project_title,
            "Development Board": board,
            "Project Idea": idea
        })
        
        failed_count = 0  # Reset failure count on success
        
    except Exception as e:
        failed_count += 1
        print(f"✗ Error processing {link}: {str(e)}")
        
        # Add longer delay after error
        time.sleep(random.uniform(5, 10))
        
        continue

# Save to Excel
df = pd.DataFrame(data)

if len(data) > 0:
    df.to_excel("circuitdigest_projects_improved.xlsx", index=False)
    print(f"✅ Extraction completed! Saved {len(data)} profiles to circuitdigest_projects_improved.xlsx")
    
    # Display summary
    print(f"\nSummary:")
    print(f"- Total profiles processed: {len(data)}")
    print(f"- Profiles with project titles: {len([d for d in data if d['Project Title'] != 'Not provided'])}")
    print(f"- Profiles with development boards: {len([d for d in data if d['Development Board'] != 'Not provided'])}")
    print(f"- Profiles with project ideas: {len([d for d in data if d['Project Idea'] != 'Not provided'])}")
else:
    # Create empty DataFrame with expected columns
    empty_df = pd.DataFrame(columns=["Name", "Profile Link", "About", "Project Title", "Development Board", "Project Idea"])
    empty_df.to_excel("circuitdigest_projects_improved.xlsx", index=False)
    print("⚠️  No profiles found. Created empty Excel file.")

driver.quit()
print("🏁 Script completed!")
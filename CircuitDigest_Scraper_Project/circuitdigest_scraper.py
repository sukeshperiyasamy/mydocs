from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
import time
import pandas as pd
from bs4 import BeautifulSoup

# Setup browser
options = Options()
options.add_argument("--start-maximized")

driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)

# Open main members page
members_url = "https://circuitdigest.com/contest/smart-home-and-wearables-project-contest-2025/members/"
print(f"Opening URL: {members_url}")
driver.get(members_url)
time.sleep(10)  # Give more time to load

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

# If still no profiles found, try to debug the page structure
if len(profile_links) == 0:
    print("\nDebugging page structure...")
    # Get page source to examine
    soup = BeautifulSoup(driver.page_source, "html.parser")
    
    # Look for any links
    all_links = soup.find_all("a", href=True)
    user_links = [link for link in all_links if any(keyword in link.get("href", "") for keyword in ["/user/", "/profile/", "/member/"])]
    
    print(f"Found {len(all_links)} total links on page")
    print(f"Found {len(user_links)} potential user/profile links")
    
    if user_links:
        print("Sample user links found:")
        for link in user_links[:3]:
            print(f"  - {link.get('href')}")
            profile_links.append(link.get("href"))

print("Total profiles found:", len(profile_links))

data = []

# Visit each profile with improved extraction and debugging
print(f"\nStarting extraction of profiles...")
max_profiles = min(25, len(profile_links))  # Process up to 25 profiles
print(f"Processing {max_profiles} profiles out of {len(profile_links)} found\n")

for i, link in enumerate(profile_links[:max_profiles]):
    print(f"URL: {link}")
    
    try:
        driver.get(link)
        time.sleep(5)  # Give more time for page to load

        # Wait for page to fully load
        driver.implicitly_wait(10)
        
        soup = BeautifulSoup(driver.page_source, "html.parser")
        
        # Debug: Print page title and basic structure
        print(f"Page title: {driver.title}")
        
        # Method 1: Try to find name from multiple possible locations
        name = "Not Found"
        
        # Try different selectors for name
        name_selectors = [
            "h1",
            ".profile-name", 
            ".user-name",
            "h1.page-title",
            "h2",
            ".member-name"
        ]
        
        for selector in name_selectors:
            name_elem = soup.select_one(selector)
            if name_elem and name_elem.text.strip():
                name = name_elem.text.strip()
                print(f"✓ Found name with selector '{selector}': {name}")
                break
        
        if name == "Not Found":
            print("✗ Could not find name with any selector")

        # Method 2: About section - try multiple approaches
        about = "Not provided"
        
        about_selectors = [
            "div.user-about",
            ".user-description",
            ".profile-about",
            ".bio",
            ".description"
        ]
        
        for selector in about_selectors:
            about_elem = soup.select_one(selector)
            if about_elem and about_elem.text.strip():
                about = about_elem.text.strip()
                print(f"✓ Found about with selector '{selector}': {about[:50]}...")
                break
        
        # Method 3: Project information - improved extraction
        project_title = "Not provided"
        board = "Not provided"
        idea = "Not provided"

        # Get all text content for analysis
        page_text = soup.get_text("\n")
        
        # Print some of the page content for debugging
        print(f"\nPage content sample (first 500 chars):\n{page_text[:500]}...\n")
        
        # Try to find project information in various formats
        lines = [line.strip() for line in page_text.split("\n") if line.strip()]
        
        for i, line in enumerate(lines):
            # Look for project title variations
            if any(keyword in line.lower() for keyword in ["project title", "project tilte", "title:"]):
                if i + 1 < len(lines):
                    project_title = lines[i + 1]
                    print(f"✓ Found project title: {project_title}")
            
            # Look for development board
            elif any(keyword in line.lower() for keyword in ["development board", "board:", "hardware:"]):
                if i + 1 < len(lines):
                    board = lines[i + 1] 
                    print(f"✓ Found board: {board}")
            
            # Look for project idea
            elif any(keyword in line.lower() for keyword in ["project idea", "idea:", "description:"]):
                # Get next few lines for idea
                idea_lines = []
                for j in range(i + 1, min(i + 6, len(lines))):
                    if lines[j] and not any(stop_word in lines[j].lower() for stop_word in ["project", "board", "title"]):
                        idea_lines.append(lines[j])
                    else:
                        break
                if idea_lines:
                    idea = " ".join(idea_lines)
                    print(f"✓ Found idea: {idea[:100]}...")
        
        # Alternative method: Look for specific HTML structures
        # Try to find form fields or specific containers
        form_fields = soup.find_all(["input", "textarea", "div"], attrs={"name": True})
        for field in form_fields:
            field_name = field.get("name", "").lower()
            field_value = field.get("value") or field.text.strip()
            
            if "title" in field_name and field_value:
                project_title = field_value
                print(f"✓ Found project title in form field: {project_title}")
            elif "board" in field_name and field_value:
                board = field_value
                print(f"✓ Found board in form field: {board}")
            elif "idea" in field_name and field_value:
                idea = field_value
                print(f"✓ Found idea in form field: {idea[:100]}...")

    except Exception as e:
        print(f"✗ Error processing {link}: {str(e)}")
        name = "Error"
        about = "Error occurred"
        project_title = "Error"
        board = "Error"
        idea = "Error"

    print(f"📝 Final extracted data:")
    print(f"   Name: {name}")
    print(f"   About: {about[:50]}{'...' if len(about) > 50 else ''}")
    print(f"   Project Title: {project_title}")
    print(f"   Board: {board}")
    print(f"   Idea: {idea[:50]}{'...' if len(idea) > 50 else ''}")

    data.append({
        "Name": name,
        "Profile Link": link,
        "About": about,
        "Project Title": project_title,
        "Development Board": board,
        "Project Idea": idea
    })
    
    # Small delay between requests to be respectful
    time.sleep(2)

# Save to Excel
df = pd.DataFrame(data)

if len(data) > 0:
    df.to_excel("circuitdigest_projects.xlsx", index=False)
    print(f"✅ Extraction completed & saved {len(data)} profiles!")
else:
    # Create empty DataFrame with expected columns
    empty_df = pd.DataFrame(columns=["Name", "Profile Link", "About", "Project Title", "Development Board", "Project Idea"])
    empty_df.to_excel("circuitdigest_projects.xlsx", index=False)
    print("⚠️  No profiles found. Created empty Excel file.")

driver.quit()
print("✅ Extraction completed & saved!")

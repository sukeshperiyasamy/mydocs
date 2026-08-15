from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
import time
import pandas as pd
from bs4 import BeautifulSoup
import re

# Setup browser with additional options for stability
options = Options()
options.add_argument("--start-maximized")
options.add_argument("--no-sandbox")
options.add_argument("--disable-dev-shm-usage")

driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)

# Open main members page
members_url = "https://circuitdigest.com/contest/smart-home-and-wearables-project-contest-2025/members/"
print(f"Opening URL: {members_url}")
driver.get(members_url)
time.sleep(10)

print(f"Page title: {driver.title}")
print(f"Current URL: {driver.current_url}")

# Get all profile links
profile_links = []

# Find profile links using the working selector
profiles = driver.find_elements(By.CSS_SELECTOR, "a[href*='/user/']")
print(f"Found {len(profiles)} profile elements")

for profile in profiles:
    link = profile.get_attribute("href")
    if link and "/user/" in link and link not in profile_links:
        profile_links.append(link)

# Remove duplicates and limit
profile_links = list(set(profile_links))[:30]  # Process first 30 unique profiles
print(f"Processing {len(profile_links)} unique profiles")

data = []

# Visit each profile with improved extraction
for i, link in enumerate(profile_links):
    print(f"\n=== Processing profile {i+1}/{len(profile_links)} ===")
    print(f"URL: {link}")
    
    try:
        driver.get(link)
        time.sleep(4)
        
        soup = BeautifulSoup(driver.page_source, "html.parser")
        
        # Extract name from URL as fallback
        url_username = link.split("/user/")[-1].replace("/", "").replace("-", " ")
        # Clean email-like usernames
        if "gmail" in url_username:
            clean_username = url_username.replace("gmail-com", "").replace("@", " ").strip().title()
        else:
            clean_username = url_username.replace("-", " ").title()
        
        name = clean_username  # Use cleaned username as default
        
        # Try to find actual name in page content
        page_text = soup.get_text(" ")
        
        # Look for name patterns in the content
        name_patterns = [
            r"Name[:\s]+([A-Za-z\s]+)",
            r"Username[:\s]+([A-Za-z\s]+)",
            r"Profile[:\s]+([A-Za-z\s]+)"
        ]
        
        for pattern in name_patterns:
            match = re.search(pattern, page_text, re.IGNORECASE)
            if match and len(match.group(1).strip()) > 2:
                potential_name = match.group(1).strip()
                if not any(generic in potential_name.lower() for generic in ["user", "profile", "circuit", "digest"]):
                    name = potential_name
                    print(f"✓ Found name in content: {name}")
                    break
        
        # About section
        about = "Not provided"
        about_selectors = ["div.user-about", ".user-description", ".profile-about", ".bio", ".description"]
        
        for selector in about_selectors:
            about_elem = soup.select_one(selector)
            if about_elem and about_elem.text.strip():
                about = about_elem.text.strip()
                break
        
        # Project information extraction with improved logic
        project_title = "Not provided"
        board = "Not provided"
        idea = "Not provided"
        
        # Get clean text lines
        lines = [line.strip() for line in page_text.split("\\n") if line.strip()]
        
        # Filter out navigation and irrelevant content
        relevant_lines = []
        skip_terms = ["overview", "rules", "faq", "participants", "submissions", "resources", 
                     "tutorials", "techforum", "logout", "my account", "digikey", "skip to content",
                     "circuit digest", "expand", "india electronics"]
        
        for line in lines:
            if (len(line) > 5 and 
                not any(term in line.lower() for term in skip_terms) and
                not line.startswith("(") and
                not line.endswith(")")):
                relevant_lines.append(line)
        
        print(f"Analyzing {len(relevant_lines)} relevant content lines...")
        
        # Extract project information with context awareness
        i = 0
        while i < len(relevant_lines):
            line = relevant_lines[i].lower()
            
            # Project title extraction
            if any(keyword in line for keyword in ["project title", "project name", "title:"]):
                if i + 1 < len(relevant_lines):
                    candidate = relevant_lines[i + 1]
                    if len(candidate) > 5 and not any(skip in candidate.lower() for skip in ["edit", "project", "board"]):
                        project_title = candidate
                        print(f"✓ Found project title: {project_title}")
            
            # Development board extraction
            elif any(keyword in line for keyword in ["development board", "board:", "hardware:", "microcontroller", "esp32", "arduino"]):
                if i + 1 < len(relevant_lines):
                    candidate = relevant_lines[i + 1]
                    if len(candidate) > 3:
                        board = candidate
                        print(f"✓ Found board: {board}")
                elif "esp32" in line or "arduino" in line:
                    # Extract board name from the same line
                    board_match = re.search(r"(ESP32[^\\s]*|Arduino[^\\s]*|[A-Z0-9-]{5,})", relevant_lines[i], re.IGNORECASE)
                    if board_match:
                        board = board_match.group(1)
                        print(f"✓ Found board in line: {board}")
            
            # Project idea extraction
            elif any(keyword in line for keyword in ["project idea", "description:", "project description", "idea:"]):
                idea_parts = []
                j = i + 1
                while j < len(relevant_lines) and len(idea_parts) < 3:
                    candidate = relevant_lines[j]
                    if (len(candidate) > 15 and 
                        not any(stop in candidate.lower() for stop in ["project title", "board", "development", "edit"])):
                        idea_parts.append(candidate)
                    j += 1
                
                if idea_parts:
                    idea = " ".join(idea_parts)[:300]  # Limit to 300 chars
                    print(f"✓ Found idea: {idea[:60]}...")
            
            i += 1
        
        # Additional extraction attempts using form elements or specific tags
        form_inputs = soup.find_all(["input", "textarea"], {"value": True})
        for inp in form_inputs:
            value = inp.get("value", "").strip()
            name_attr = inp.get("name", "").lower()
            
            if "title" in name_attr and len(value) > 5:
                project_title = value
                print(f"✓ Found project title in form: {project_title}")
            elif "board" in name_attr and len(value) > 3:
                board = value
                print(f"✓ Found board in form: {board}")
            elif "idea" in name_attr and len(value) > 15:
                idea = value[:300]
                print(f"✓ Found idea in form: {idea[:60]}...")
        
    except Exception as e:
        print(f"✗ Error processing {link}: {str(e)}")
        name = f"Error_{i+1}"
        about = "Error occurred"
        project_title = "Error"
        board = "Error" 
        idea = "Error"
    
    # Final output for this profile
    print(f"📝 Extracted Data:")
    print(f"   Name: {name}")
    print(f"   About: {about[:50] + '...' if len(about) > 50 else about}")
    print(f"   Project Title: {project_title}")
    print(f"   Board: {board}")
    print(f"   Idea: {idea[:50] + '...' if len(idea) > 50 else idea}")
    
    data.append({
        "Name": name,
        "Profile Link": link,
        "About": about,
        "Project Title": project_title,
        "Development Board": board,
        "Project Idea": idea
    })
    
    # Brief pause between requests
    time.sleep(2)

# Save results to Excel
df = pd.DataFrame(data)

if len(data) > 0:
    filename = "circuitdigest_projects_final.xlsx"
    df.to_excel(filename, index=False)
    
    print(f"\n✅ SUCCESS! Extracted {len(data)} profiles and saved to {filename}")
    print(f"\n📊 Summary Statistics:")
    print(f"   • Total profiles: {len(data)}")
    print(f"   • Profiles with project titles: {len([d for d in data if d['Project Title'] != 'Not provided' and d['Project Title'] != 'Error'])}")
    print(f"   • Profiles with boards specified: {len([d for d in data if d['Development Board'] != 'Not provided' and d['Development Board'] != 'Error'])}")
    print(f"   • Profiles with project ideas: {len([d for d in data if d['Project Idea'] != 'Not provided' and d['Project Idea'] != 'Error'])}")
    
    # Show sample of successful extractions
    successful_projects = [d for d in data if d['Project Title'] != 'Not provided' and d['Project Title'] != 'Error']
    if successful_projects:
        print(f"\n🎯 Sample successful extractions:")
        for i, proj in enumerate(successful_projects[:3]):
            print(f"   {i+1}. {proj['Name']}: {proj['Project Title']}")
else:
    print("⚠️ No data extracted")

driver.quit()
print("\n🏁 Script completed successfully!")
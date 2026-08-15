from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
import time
import pandas as pd
from bs4 import BeautifulSoup
import re

# Setup browser 
options = Options()
options.add_argument("--start-maximized")

driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)

print("🚀 Starting CircuitDigest Contest Scraper")
print("=" * 50)

# Open main members page
members_url = "https://circuitdigest.com/contest/smart-home-and-wearables-project-contest-2025/members/"
print(f"📍 Opening: {members_url}")
driver.get(members_url)
time.sleep(8)

print(f"📄 Page loaded: {driver.title}")

# Get all unique profile links
profile_links = set()
profiles = driver.find_elements(By.CSS_SELECTOR, "a[href*='/user/']")

for profile in profiles:
    link = profile.get_attribute("href")
    if link and "/user/" in link:
        profile_links.add(link)

profile_links = list(profile_links)[:50]  # Process first 50
print(f"🔍 Found {len(profile_links)} unique profiles to check")

data = []
successful_extractions = 0

for i, link in enumerate(profile_links):
    print(f"\\n[{i+1}/{len(profile_links)}] Processing: {link.split('/user/')[-1]}")
    
    try:
        driver.get(link)
        time.sleep(3)
        
        # Get page content
        soup = BeautifulSoup(driver.page_source, "html.parser")
        page_text = soup.get_text(" ", strip=True)
        
        # Quick check if profile has project data
        has_project_data = any(keyword in page_text.lower() for keyword in [
            "project title", "development board", "project idea", "esp32", "arduino"
        ])
        
        if not has_project_data:
            print("   ⏭️  No project data found, skipping...")
            continue
        
        # Extract username from URL
        username = link.split("/user/")[-1].replace("/", "").replace("-", " ")
        username = re.sub(r'gmail\\.?com', '', username).strip()
        username = username.replace("  ", " ").title() if username else f"User_{i+1}"
        
        # Initialize data fields
        name = username
        about = "Not provided"
        project_title = "Not provided"
        board = "Not provided"
        idea = "Not provided"
        
        # Split content into clean lines
        lines = [line.strip() for line in page_text.replace("\\n", " ").split(" ") if line.strip()]
        
        # Join lines back and split by potential separators
        clean_text = " ".join(lines)
        sections = clean_text.split("Edit Project Idea")[-1] if "Edit Project Idea" in clean_text else clean_text
        
        # Extract project title
        title_patterns = [
            r"Project Title[:\\s]+(.*?)(?:Development Board|Project Idea|$)",
            r"Project Name[:\\s]+(.*?)(?:Development Board|Project Idea|$)",
        ]
        
        for pattern in title_patterns:
            match = re.search(pattern, sections, re.IGNORECASE | re.DOTALL)
            if match:
                title_candidate = match.group(1).strip()
                if len(title_candidate) > 3 and len(title_candidate) < 200:
                    project_title = title_candidate
                    break
        
        # Extract development board
        board_patterns = [
            r"Development Board[:\\s]+(.*?)(?:Project Idea|Project Title|$)",
            r"Hardware[:\\s]+(.*?)(?:Project Idea|Project Title|$)",
        ]
        
        for pattern in board_patterns:
            match = re.search(pattern, sections, re.IGNORECASE | re.DOTALL)
            if match:
                board_candidate = match.group(1).strip()
                if len(board_candidate) > 2 and len(board_candidate) < 100:
                    board = board_candidate
                    break
        
        # Extract project idea
        idea_patterns = [
            r"Project Idea[:\\s]+(.*?)(?:Project Title|Development Board|$)",
            r"Project Description[:\\s]+(.*?)(?:Project Title|Development Board|$)",
        ]
        
        for pattern in idea_patterns:
            match = re.search(pattern, sections, re.IGNORECASE | re.DOTALL)
            if match:
                idea_candidate = match.group(1).strip()
                if len(idea_candidate) > 10:
                    idea = idea_candidate[:500]  # Limit length
                    break
        
        # Clean extracted data
        project_title = re.sub(r'\\s+', ' ', project_title).strip()
        board = re.sub(r'\\s+', ' ', board).strip()
        idea = re.sub(r'\\s+', ' ', idea).strip()
        
        # Only add if we found meaningful project data
        if (project_title != "Not provided" or 
            board != "Not provided" or 
            idea != "Not provided"):
            
            successful_extractions += 1
            
            print(f"   ✅ Success! Found project data:")
            print(f"      👤 Name: {name}")
            print(f"      📋 Title: {project_title}")
            print(f"      🔧 Board: {board}")
            print(f"      💡 Idea: {idea[:80]}{'...' if len(idea) > 80 else ''}")
            
            data.append({
                "Name": name,
                "Profile Link": link,
                "About": about,
                "Project Title": project_title,
                "Development Board": board,
                "Project Idea": idea
            })
        else:
            print("   ❌ No meaningful project data extracted")
            
    except Exception as e:
        print(f"   ⚠️  Error: {str(e)[:50]}...")
        continue
    
    # Don't overload the server
    if successful_extractions >= 20:  # Stop after 20 successful extractions
        print(f"\\n🎯 Reached target of {successful_extractions} profiles with project data!")
        break

# Save results
print(f"\\n{'='*50}")
print("💾 SAVING RESULTS")

if data:
    df = pd.DataFrame(data)
    filename = "circuitdigest_contest_projects.xlsx"
    df.to_excel(filename, index=False)
    
    print(f"✅ Saved {len(data)} profiles to '{filename}'")
    print(f"\\n📊 EXTRACTION SUMMARY:")
    print(f"   • Total profiles processed: {len(profile_links)}")
    print(f"   • Successful extractions: {len(data)}")
    print(f"   • Success rate: {len(data)/len(profile_links)*100:.1f}%")
    
    # Count non-empty fields
    titles_count = sum(1 for d in data if d['Project Title'] != 'Not provided')
    boards_count = sum(1 for d in data if d['Development Board'] != 'Not provided')
    ideas_count = sum(1 for d in data if d['Project Idea'] != 'Not provided')
    
    print(f"   • Profiles with titles: {titles_count}")
    print(f"   • Profiles with boards: {boards_count}")
    print(f"   • Profiles with ideas: {ideas_count}")
    
    print(f"\\n🎯 TOP PROJECT TITLES:")
    for i, item in enumerate(data[:5], 1):
        if item['Project Title'] != 'Not provided':
            print(f"   {i}. {item['Name']}: {item['Project Title']}")
    
else:
    print("❌ No project data found to save")

driver.quit()
print(f"\\n🏁 Scraping completed successfully!")
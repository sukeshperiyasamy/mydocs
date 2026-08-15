from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
import pandas as pd
from bs4 import BeautifulSoup
import re

# Setup browser with optimized settings
options = Options()
options.add_argument("--start-maximized")
options.add_argument("--disable-blink-features=AutomationControlled")
options.add_experimental_option("excludeSwitches", ["enable-automation"])
options.add_experimental_option('useAutomationExtension', False)

driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")

# Initialize data storage
all_profile_data = []
processed_urls = set()  # Track processed URLs to avoid duplicates
participant_count = 0

def extract_full_page_content(profile_url):
    """Extract ALL visible content from a profile page"""
    global participant_count
    
    # Skip if already processed
    if profile_url in processed_urls:
        return None
    
    participant_count += 1
    processed_urls.add(profile_url)
    
    print(f"\n👤 Participant #{participant_count}: {profile_url}")
    
    try:
        # Navigate to profile
        driver.get(profile_url)
        time.sleep(3)
        
        # Wait for page to load completely
        WebDriverWait(driver, 10).until(
            lambda d: d.execute_script("return document.readyState") == "complete"
        )
        
        # Get ALL visible text content (like CTRL+A + CTRL+C)
        body = driver.find_element(By.TAG_NAME, "body")
        full_content = body.text
        
        # Also get HTML content using BeautifulSoup
        soup = BeautifulSoup(driver.page_source, "html.parser")
        
        # Remove script and style elements
        for script in soup(["script", "style"]):
            script.decompose()
        
        # Get clean text
        clean_text = soup.get_text()
        
        # Clean up the text (remove excessive whitespace)
        lines = [line.strip() for line in clean_text.split('\n') if line.strip()]
        cleaned_content = '\n'.join(lines)
        
        # Use the longer/more complete content
        final_content = full_content if len(full_content) > len(cleaned_content) else cleaned_content
        
        print(f"✅ Extracted {len(final_content)} characters")
        print(f"📄 Preview: {final_content[:150]}...")
        
        return {
            "Participant_Number": participant_count,
            "Profile_URL": profile_url,
            "Full_Page_Content": final_content,
            "Content_Length": len(final_content),
            "Extraction_Timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
        }
        
    except Exception as e:
        print(f"❌ Error extracting content: {e}")
        return {
            "Participant_Number": participant_count,
            "Profile_URL": profile_url,
            "Full_Page_Content": f"ERROR: {str(e)}",
            "Content_Length": 0,
            "Extraction_Timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
        }

def save_data_incrementally(data, filename="circuitdigest_all_participants.xlsx"):
    """Save data incrementally to avoid losing progress"""
    if data:
        df = pd.DataFrame(data)
        df.to_excel(filename, index=False)
        print(f"💾 Saved {len(data)} participants to {filename}")

def extract_profiles_from_page(page_url, page_num):
    """Extract profiles from a single page and process them immediately"""
    print(f"\n📄 Processing Page {page_num}: {page_url}")
    driver.get(page_url)
    time.sleep(5)
    
    # Get profile links from current page
    soup = BeautifulSoup(driver.page_source, "html.parser")
    
    # Find all user profile links
    profile_links = []
    user_links = soup.find_all("a", href=True)
    
    for link in user_links:
        href = link.get("href")
        if href and "/user/" in href and "?um_action=edit" not in href:
            # Make sure it's a full URL
            if href.startswith("/"):
                href = "https://circuitdigest.com" + href
            elif not href.startswith("http"):
                href = "https://circuitdigest.com/" + href
            
            # Skip if already processed
            if href not in processed_urls and href not in profile_links:
                profile_links.append(href)
    
    print(f"🔍 Found {len(profile_links)} new profiles on page {page_num}")
    
    # Process each profile immediately
    page_data = []
    for profile_url in profile_links:
        participant_data = extract_full_page_content(profile_url)
        if participant_data:
            page_data.append(participant_data)
            all_profile_data.append(participant_data)
            
            # Save progress every 10 participants
            if len(all_profile_data) % 10 == 0:
                save_data_incrementally(all_profile_data)
        
        # Small delay between requests
        time.sleep(1)
    
    print(f"✅ Page {page_num} complete: Processed {len(page_data)} new participants")
    return len(page_data)

def main():
    print("🚀 Starting SYSTEMATIC CircuitDigest Participants Extraction")
    print("📋 Processing participants page by page, row by row")
    print("💾 Saving progress continuously to prevent data loss")
    print("⏳ This will take several hours for all participants...\n")
    
    base_url = "https://circuitdigest.com/contest/smart-home-and-wearables-project-contest-2025/members/"
    page_num = 1
    consecutive_empty_pages = 0
    total_processed = 0
    
    # Process pages one by one
    while consecutive_empty_pages < 3 and page_num <= 50:
        # Construct page URL
        if page_num == 1:
            page_url = base_url
        else:
            page_url = f"{base_url}?page={page_num}"
        
        try:
            # Extract and process profiles from this page
            profiles_processed = extract_profiles_from_page(page_url, page_num)
            
            if profiles_processed == 0:
                consecutive_empty_pages += 1
                print(f"⚠️ No new profiles found on page {page_num}. Empty pages: {consecutive_empty_pages}/3")
            else:
                consecutive_empty_pages = 0  # Reset counter
                total_processed += profiles_processed
            
            print(f"📊 Progress: Page {page_num} | Total participants processed: {len(all_profile_data)}")
            
        except Exception as e:
            print(f"❌ Error processing page {page_num}: {e}")
            consecutive_empty_pages += 1
        
        page_num += 1
    
    # Final save
    print("\n" + "="*60)
    print("EXTRACTION COMPLETE!")
    print("="*60)
    
    final_filename = f"circuitdigest_final_{len(all_profile_data)}_participants.xlsx"
    save_data_incrementally(all_profile_data, final_filename)
    
    print(f"✅ Successfully extracted content from {len(all_profile_data)} participants")
    print(f"📁 Final data saved to: {final_filename}")
    print(f"📊 Each row contains complete page content from one participant")
    print(f"🎯 Content ranges from {min([d['Content_Length'] for d in all_profile_data if d['Content_Length'] > 0], default=0)} to {max([d['Content_Length'] for d in all_profile_data], default=0)} characters per participant")
    
    driver.quit()

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print(f"\n⚠️ Extraction interrupted by user")
        if all_profile_data:
            save_data_incrementally(all_profile_data, f"circuitdigest_interrupted_{len(all_profile_data)}_participants.xlsx")
            print(f"💾 Progress saved: {len(all_profile_data)} participants")
        try:
            driver.quit()
        except:
            pass
    except Exception as e:
        print(f"\n❌ Fatal error: {e}")
        if all_profile_data:
            save_data_incrementally(all_profile_data, f"circuitdigest_error_backup_{len(all_profile_data)}_participants.xlsx")
            print(f"💾 Backup saved: {len(all_profile_data)} participants")
        try:
            driver.quit()
        except:
            pass
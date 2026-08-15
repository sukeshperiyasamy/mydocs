from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import time
import pandas as pd
from bs4 import BeautifulSoup
import re
import os

print("🚀 CircuitDigest ALL Participants Scraper v2.0")
print("🎯 Target: Extract ALL 2113+ participants systematically")
print("=" * 60)

# Setup browser with fresh session (more reliable)
options = Options()
options.add_argument("--start-maximized")
options.add_argument("--disable-blink-features=AutomationControlled")
options.add_experimental_option("excludeSwitches", ["enable-automation"])
options.add_experimental_option('useAutomationExtension', False)
options.add_argument("--no-sandbox")
options.add_argument("--disable-dev-shm-usage")

print("🌟 Starting Chrome session...")
driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
print("✅ Chrome session started!")

def aggressive_scroll_and_load():
    """Use aggressive scrolling + button clicking to load ALL participants"""
    url = "https://circuitdigest.com/contest/smart-home-and-wearables-project-contest-2025/members/"
    print(f"🔗 Opening: {url}")
    
    driver.get(url)
    time.sleep(8)  # Longer initial wait
    
    all_links = set()  # Use set for instant deduplication
    scroll_attempts = 0
    max_attempts = 200
    consecutive_no_change = 0
    
    while scroll_attempts < max_attempts and consecutive_no_change < 10:
        scroll_attempts += 1
        
        # Get current profile count before actions
        before_count = len(all_links)
        
        # STRATEGY 1: Multiple scroll methods
        print(f"📜 Scroll attempt #{scroll_attempts}")
        
        # Scroll to very bottom
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(3)
        
        # Scroll by large chunks  
        for i in range(3):
            driver.execute_script("window.scrollBy(0, 1500);")
            time.sleep(1)
        
        # STRATEGY 2: Look for and click ANY possible load buttons
        button_clicked = False
        try:
            # Comprehensive button search
            button_selectors = [
                "button",  # All buttons
                "[onclick]",  # Elements with onclick
                "a[href='#']",  # Links with hash
                "*[class*='load']",  # Elements with 'load' in class
                "*[class*='more']",  # Elements with 'more' in class 
                "*[class*='show']",  # Elements with 'show' in class
                "*[id*='load']",    # Elements with 'load' in ID
                "*[id*='more']",    # Elements with 'more' in ID
            ]
            
            for selector in button_selectors:
                try:
                    elements = driver.find_elements(By.CSS_SELECTOR, selector)
                    for element in elements:
                        if element.is_displayed():
                            text = element.text.lower()
                            if any(word in text for word in ['load', 'more', 'show', 'next', 'continue']):
                                print(f"🔘 Found button: '{element.text[:30]}...' - clicking!")
                                try:
                                    driver.execute_script("arguments[0].click();", element)
                                    time.sleep(4)
                                    button_clicked = True
                                    break
                                except:
                                    continue
                    if button_clicked:
                        break
                except:
                    continue
        except Exception as e:
            print(f"🤷 Button search error: {str(e)[:50]}...")
        
        # STRATEGY 3: Trigger scroll events that might load content
        driver.execute_script("""
            window.dispatchEvent(new Event('scroll'));
            window.dispatchEvent(new Event('resize'));
        """)
        time.sleep(2)
        
        # STRATEGY 4: Extract links from current page state
        try:
            soup = BeautifulSoup(driver.page_source, "html.parser")
            
            # Find all user profile links
            for a in soup.find_all("a", href=True):
                href = a.get("href")
                if href and "/user/" in href:
                    if href.startswith("/"):
                        href = "https://circuitdigest.com" + href
                    all_links.add(href)
            
            # Also search for URLs in text content using regex
            text_content = driver.page_source
            url_pattern = r'https://circuitdigest\.com/[^\\s"\'>]*?/user/[^\\s"\'/]*'
            regex_urls = re.findall(url_pattern, text_content)
            for url in regex_urls:
                all_links.add(url)
                
        except Exception as e:
            print(f"❌ Link extraction error: {str(e)[:50]}...")
        
        # Check progress
        after_count = len(all_links)
        new_links = after_count - before_count
        
        print(f"📊 Found {after_count} total links (+{new_links} new)")
        
        if new_links == 0:
            consecutive_no_change += 1
            print(f"⚠️ No new links found (attempt {consecutive_no_change}/10)")
        else:
            consecutive_no_change = 0  # Reset
        
        # Progress milestones
        if after_count >= 2100:
            print("🎉 EXCELLENT! Found 2100+ participants - likely got them all!")
            break
        elif after_count >= 2000:
            print("🎯 GREAT! Found 2000+ participants!")
        elif after_count >= 1500:
            print("✅ Good progress! Found 1500+ participants")
        
        # Longer wait every 20 attempts
        if scroll_attempts % 20 == 0:
            print(f"⏳ Taking longer break at attempt {scroll_attempts}...")
            time.sleep(10)
        
    print(f"\\n🏁 Scrolling complete! Final results:")
    print(f"📊 Total scroll attempts: {scroll_attempts}")
    print(f"🎯 Total unique participants found: {len(all_links)}")
    
    return list(all_links)

def extract_profile_content(profile_url, participant_num):
    """Extract full content from one profile"""
    print(f"\\n👤 Participant #{participant_num}: {profile_url[-50:]}...")
    
    try:
        driver.get(profile_url)
        time.sleep(3)
        
        # Get all visible text
        body = driver.find_element(By.TAG_NAME, "body")
        content = body.text
        
        # Clean up content
        lines = [line.strip() for line in content.split('\\n') if line.strip()]
        clean_content = '\\n'.join(lines)
        
        print(f"✅ Extracted {len(clean_content)} characters")
        
        return {
            "Participant_Number": participant_num,
            "Profile_URL": profile_url,
            "Full_Page_Content": clean_content,
            "Content_Length": len(clean_content),
            "Extraction_Timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
        }
        
    except Exception as e:
        print(f"❌ Error: {str(e)[:50]}...")
        return {
            "Participant_Number": participant_num,
            "Profile_URL": profile_url,
            "Full_Page_Content": f"ERROR: {str(e)}",
            "Content_Length": 0,
            "Extraction_Timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
        }

def save_progress(data, suffix=""):
    """Save data with timestamp"""
    filename = f"circuitdigest_all_{len(data)}_participants{suffix}.xlsx"
    df = pd.DataFrame(data)
    df.to_excel(filename, index=False)
    print(f"💾 Saved {len(data)} participants to {filename}")
    return filename

def main():
    try:
        print("\\n" + "="*60)
        print("PHASE 1: Discovering ALL participants")
        print("="*60)
        
        # Get all profile links
        all_profile_links = aggressive_scroll_and_load()
        
        if not all_profile_links:
            print("❌ No profile links found! Exiting.")
            return
        
        print(f"\\n🎉 Discovery complete! Found {len(all_profile_links)} participants")
        
        if len(all_profile_links) >= 2000:
            print("🏆 EXCELLENT! Got 2000+ participants - comprehensive coverage!")
        elif len(all_profile_links) >= 1500:
            print("✅ GOOD! Got 1500+ participants - good coverage!")
        else:
            print("⚠️ Got fewer than 1500 - may need another run for complete coverage")
        
        # Show sample URLs for verification
        print("\\n📋 Sample URLs:")
        for i, url in enumerate(all_profile_links[:5]):
            print(f"   {i+1}. {url}")
        print(f"   ... and {len(all_profile_links) - 5} more")
        
        print("\\n" + "="*60)
        print("PHASE 2: Extracting content from each participant")
        print("="*60)
        
        all_data = []
        batch_size = 25  # Save every 25 participants
        
        for i, profile_url in enumerate(all_profile_links):
            participant_data = extract_profile_content(profile_url, i + 1)
            all_data.append(participant_data)
            
            # Save progress regularly
            if (i + 1) % batch_size == 0:
                save_progress(all_data, f"_progress_{i+1}")
                print(f"🎉 Progress: {i + 1}/{len(all_profile_links)} completed")
            
            # Small delay between requests
            time.sleep(1)
        
        # Final save
        final_file = save_progress(all_data, "_FINAL")
        
        print(f"\\n🏆 MISSION ACCOMPLISHED!")
        print(f"📊 Total participants processed: {len(all_data)}")
        print(f"📁 Final data: {final_file}")
        
    except KeyboardInterrupt:
        print("\\n⚠️ Interrupted by user")
        if 'all_data' in locals() and all_data:
            save_progress(all_data, "_interrupted")
    except Exception as e:
        print(f"\\n❌ Error: {e}")
        if 'all_data' in locals() and all_data:
            save_progress(all_data, "_error_backup")
    finally:
        driver.quit()
        print("👋 Browser closed")

if __name__ == "__main__":
    main()
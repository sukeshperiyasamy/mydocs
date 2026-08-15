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
import os

def dedupe_keep_order(seq):
    """Remove duplicates but preserve original order"""
    seen = set()
    result = []
    for item in seq:
        if item not in seen:
            seen.add(item)
            result.append(item)
    return result

def login_to_circuitdigest(driver):
    """Login to CircuitDigest to access full profile content"""
    print("🔐 Logging into CircuitDigest...")
    
    # Check if credentials file exists
    if not os.path.exists("credentials.txt"):
        print("❌ credentials.txt file not found!")
        print("📝 Please create credentials.txt with:")
        print("   Line 1: your_email@example.com")
        print("   Line 2: your_password")
        return False
    
    try:
        # Read credentials
        with open("credentials.txt", "r") as f:
            email = f.readline().strip()
            password = f.readline().strip()
        
        if not email or password:
            print("❌ Empty credentials in file!")
            return False
        
        print(f"📧 Using email: {email[:3]}***@{email.split('@')[1] if '@' in email else 'unknown'}")
        
        # Navigate to login page
        driver.get("https://circuitdigest.com/user/login")
        time.sleep(5)
        
        # Try different possible field names for email
        email_field = None
        for field_name in ["name", "email", "mail", "username"]:
            try:
                email_field = driver.find_element(By.NAME, field_name)
                print(f"📧 Found email field with name: {field_name}")
                break
            except:
                continue
        
        if not email_field:
            print("❌ Could not find email field.")
            return False
        
        # Enter email
        email_field.clear()
        email_field.send_keys(email)
        
        # Find password field
        password_field = None
        for field_name in ["pass", "password", "passwd"]:
            try:
                password_field = driver.find_element(By.NAME, field_name)
                break
            except:
                continue
        
        if not password_field:
            return False
        
        # Enter password
        password_field.clear()
        password_field.send_keys(password)
        
        # Find and click login button
        try:
            login_button = driver.find_element(By.ID, "edit-submit")
        except:
            try:
                login_button = driver.find_element(By.XPATH, "//input[@type='submit']")
            except:
                return False
        
        login_button.click()
        time.sleep(8)
        
        # Check if login was successful
        current_url = driver.current_url
        if "login" not in current_url.lower():
            print("✅ Login successful!")
            return True
        else:
            print("⚠️ Login status unclear. Continuing anyway...")
            return True
            
    except Exception as e:
        print(f"❌ Error during login: {e}")
        return False

# Setup browser with fallback approach
driver = None
use_profile = True

# Try to use existing Chrome profile first
try:
    print("🔐 Attempting to use existing Chrome profile...")
    profile_options = Options()
    profile_options.add_argument("--start-maximized")
    profile_options.add_argument("--disable-blink-features=AutomationControlled")
    profile_options.add_experimental_option("excludeSwitches", ["enable-automation"])
    profile_options.add_experimental_option('useAutomationExtension', False)
    profile_options.add_argument(r"--user-data-dir=C:\Users\sukes\AppData\Local\Google\Chrome\User Data")
    profile_options.add_argument("--profile-directory=Default")
    
    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=profile_options)
    print("✅ Successfully using existing Chrome profile!")
    
except Exception as e:
    print(f"⚠️ Could not use existing Chrome profile: {str(e)[:100]}...")
    print("💡 Falling back to fresh browser session")
    driver = None

# Fallback: Use fresh browser session
if driver is None:
    try:
        print("🌟 Starting fresh Chrome session...")
        fresh_options = Options()
        fresh_options.add_argument("--start-maximized")
        fresh_options.add_argument("--disable-blink-features=AutomationControlled")
        fresh_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        fresh_options.add_experimental_option('useAutomationExtension', False)
        fresh_options.add_argument("--no-sandbox")
        fresh_options.add_argument("--disable-dev-shm-usage")
        
        driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=fresh_options)
        print("✅ Fresh Chrome session started successfully!")
        use_profile = False
        
    except Exception as e:
        print(f"❌ Failed to start Chrome: {e}")
        exit(1)

driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")

# Initialize data storage
all_profile_data = []
participant_count = 0

def get_all_profiles_by_scrolling():
    """Load ALL participants by scrolling instead of fake pagination"""
    print("🖱️ Using scroll method to load ALL 2113+ participants...")

    url = "https://circuitdigest.com/contest/smart-home-and-wearables-project-contest-2025/members/"
    print(f"🔗 Opening: {url}")
    driver.get(url)
    time.sleep(6)

    # Get initial page height
    last_height = driver.execute_script("return document.body.scrollHeight")
    print(f"📏 Initial page height: {last_height}")
    
    scroll_count = 0
    max_scrolls = 500  # Increased safety limit for all participants

    while scroll_count < max_scrolls:
        # Scroll to bottom
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        
        # Wait for new content to load (longer delay for more content)
        time.sleep(6)
        
        # Check if page height increased (new content loaded)
        new_height = driver.execute_script("return document.body.scrollHeight")
        scroll_count += 1
        
        print(f"📏 Scroll #{scroll_count}: Page height {new_height} (was {last_height})")

        # If height didn't change, try multiple strategies
        if new_height == last_height:
            print("⏳ No height change detected. Trying multiple strategies...")
            
            # Strategy 1: Try clicking "Load More" or similar buttons
            load_more_clicked = False
            try:
                possible_selectors = [
                    "//button[contains(text(), 'Load') or contains(text(), 'More') or contains(text(), 'Show')]",
                    "//a[contains(text(), 'Load') or contains(text(), 'More') or contains(text(), 'Show')]",
                    "//div[contains(@class, 'load') or contains(@class, 'more')]",
                    "//button[contains(@class, 'load') or contains(@class, 'more')]",
                    "//*[contains(@id, 'load') or contains(@id, 'more')]"
                ]
                
                for selector in possible_selectors:
                    try:
                        buttons = driver.find_elements(By.XPATH, selector)
                        if buttons:
                            print(f"🔘 Found {len(buttons)} potential Load More buttons")
                            for button in buttons:
                                if button.is_displayed() and button.is_enabled():
                                    print("🔘 Clicking Load More button...")
                                    driver.execute_script("arguments[0].click();", button)
                                    time.sleep(5)
                                    load_more_clicked = True
                                    break
                        if load_more_clicked:
                            break
                    except Exception as e:
                        continue
                        
            except Exception as e:
                print(f"🤷 Load More button search failed: {e}")
            
            # Strategy 2: Try scrolling with different methods
            if not load_more_clicked:
                print("🔄 Trying alternative scroll methods...")
                
                # Method 1: Scroll by pixels
                driver.execute_script("window.scrollBy(0, 1000);")
                time.sleep(3)
                
                # Method 2: Scroll to specific elements
                try:
                    # Find the last visible profile and scroll past it
                    profiles = driver.find_elements(By.XPATH, "//a[contains(@href, '/user/')]")
                    if profiles:
                        last_profile = profiles[-1]
                        driver.execute_script("arguments[0].scrollIntoView(true);", last_profile)
                        time.sleep(2)
                        driver.execute_script("window.scrollBy(0, 500);")
                        time.sleep(3)
                except:
                    pass
                
                # Method 3: Multiple small scrolls
                for i in range(5):
                    driver.execute_script("window.scrollBy(0, 200);")
                    time.sleep(1)
            
            # Check height again after all strategies
            time.sleep(3)
            final_height = driver.execute_script("return document.body.scrollHeight")
            
            if final_height > new_height:
                print(f"✅ Height increased to {final_height} after alternative methods!")
                new_height = final_height
                last_height = new_height
                continue
            elif final_height == new_height:
                # No change after multiple attempts
                no_change_count = getattr(get_all_profiles_by_scrolling, 'no_change_count', 0) + 1
                get_all_profiles_by_scrolling.no_change_count = no_change_count
                
                print(f"📊 No change attempt #{no_change_count}/5")
                
                if no_change_count >= 5:
                    print("✅ No more new participants loaded after 5 attempts. Extraction complete.")
                    break
                else:
                    # Wait longer and try once more
                    time.sleep(8)
                    continue
            else:
                new_height = final_height

        else:
            # Reset no-change counter on successful scroll
            get_all_profiles_by_scrolling.no_change_count = 0

        last_height = new_height
        
        # Progress update every 20 scrolls
        if scroll_count % 20 == 0:
            # Quick count of current profiles
            try:
                current_profiles = len(driver.find_elements(By.XPATH, "//a[contains(@href, '/user/')]"))
                print(f"📈 Progress: {scroll_count} scrolls completed, ~{current_profiles} profiles visible")
            except:
                pass

    if scroll_count >= max_scrolls:
        print(f"⚠️ Reached maximum scroll limit ({max_scrolls}). Stopping.")

    print("✅ Scrolling completed. Extracting all profile links...")

    # Extract all profile links from the fully loaded page
    soup = BeautifulSoup(driver.page_source, "html.parser")
    links = []

    # Find all links that contain '/user/' - use more comprehensive search
    print("🔍 Searching for profile links using multiple methods...")
    
    # Method 1: Direct href search
    for a in soup.find_all("a", href=True):
        href = a["href"]
        if "/user/" in href:
            # Normalize to full URL
            if href.startswith("/"):
                href = "https://circuitdigest.com" + href
            elif not href.startswith("http"):
                href = "https://circuitdigest.com/" + href
                
            if href not in links:
                links.append(href)
    
    # Method 2: Search in all elements that might contain user links
    text_content = soup.get_text()
    import re
    
    # Find URLs in text content that match user pattern
    url_pattern = r'https://circuitdigest\.com/[^/]*user/[^/\s]+'
    found_urls = re.findall(url_pattern, text_content)
    
    for url in found_urls:
        if url not in links:
            links.append(url)
    
    print(f"🎯 Total unique participants found: {len(links)}")
    
    # Verification: Check if we're close to the expected 2113
    if len(links) < 2000:
        print(f"⚠️ Found {len(links)} participants - might need longer scrolling for all 2113")
        print("💡 Consider running again with longer wait times if you need all participants")
    elif len(links) >= 2000:
        print(f"✅ Great! Found {len(links)} participants - close to the expected 2113!")
    
    # Show sample links for verification
    if links:
        print("📋 Sample profile links:")
        for i, link in enumerate(links[:5]):
            print(f"   {i+1}. {link}")
        print("   ...")
        if len(links) > 5:
            print(f"   {len(links)-2}. {links[-2]}")
            print(f"   {len(links)-1}. {links[-1]}")
    
    return links

def extract_full_page_content(profile_url, participant_num):
    """Extract ALL visible content from a profile page"""
    global participant_count
    participant_count += 1
    
    print(f"\n👤 Participant #{participant_count}: {profile_url}")
    
    try:
        # Navigate to profile
        driver.get(profile_url)
        time.sleep(4)
        
        # Wait for page to load completely
        WebDriverWait(driver, 10).until(
            lambda d: d.execute_script("return document.readyState") == "complete"
        )
        
        # Get ALL visible text content (like CTRL+A + CTRL+C)
        body = driver.find_element(By.TAG_NAME, "body")
        full_content = body.text
        
        # Also get clean text with BeautifulSoup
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
        
        print(f"✅ Extracted {len(final_content)} characters from participant #{participant_count}")
        print(f"📄 Content preview: {final_content[:200]}...")
        
        return {
            "Participant_Number": participant_count,
            "Profile_URL": profile_url,
            "Full_Page_Content": final_content,
            "Content_Length": len(final_content),
            "Extraction_Timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
        }
        
    except Exception as e:
        print(f"❌ Error extracting content from {profile_url}: {e}")
        return {
            "Participant_Number": participant_count,
            "Profile_URL": profile_url,
            "Full_Page_Content": f"ERROR: {str(e)}",
            "Content_Length": 0,
            "Extraction_Timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
        }

def save_data_incrementally(data, filename="circuitdigest_all_participants.xlsx"):
    """Save data incrementally to avoid losing progress"""
    df = pd.DataFrame(data)
    df.to_excel(filename, index=False)
    print(f"💾 Saved {len(data)} participants to {filename}")

def main():
    print("🚀 Starting FULL CircuitDigest Contest Participants Extraction")
    print("📋 This will extract ALL visible content from EVERY participant profile")
    print("⏳ This may take several hours depending on the number of participants...")
    
    # Step 0: Login if using fresh session
    if not use_profile:
        print("\n" + "="*60)
        print("STEP 0: Logging into CircuitDigest")
        print("="*60)
        
        login_success = login_to_circuitdigest(driver)
        if not login_success:
            print("⚠️ Login failed, but continuing with scraping...")
        else:
            print("✅ Login successful!")
    else:
        print("✅ Using existing Chrome profile - should already be logged in")
    
    # Quick verification
    print("\n🔍 Testing profile access...")
    try:
        test_url = "https://circuitdigest.com/contest/smart-home-and-wearables-project-contest-2025/members/"
        driver.get(test_url)
        time.sleep(3)
        
        page_content = driver.page_source.lower()
        if "sign up" in page_content and "register" in page_content:
            print("⚠️ WARNING: May need login - seeing registration prompts")
        else:
            print("✅ Profile access looks good!")
            
    except Exception as e:
        print(f"⚠️ Could not verify access: {e}")
    
    print("\n⏳ Waiting 5 seconds before starting...")
    time.sleep(5)
    
    # Step 1: Get ALL profile links using scroll loading
    print("\n" + "="*60)
    print("STEP 1: Discovering ALL participants via scroll loading")
    print("="*60)
    
    all_profile_links = get_all_profiles_by_scrolling()
    
    if not all_profile_links:
        print("❌ No profile links found. Exiting.")
        driver.quit()
        return
    
    print(f"\n🎯 Found {len(all_profile_links)} total participants to process")
    
    if len(all_profile_links) >= 2000:
        print("🎉 Excellent! Found 2000+ participants - covering most/all contest participants!")
    elif len(all_profile_links) >= 1500:
        print("✅ Good coverage! Found 1500+ participants")
    else:
        print("⚠️ Found fewer participants than expected. You may want to run again for complete coverage.")
    
    # Step 2: Visit each profile and extract full content
    print("\n" + "="*60)
    print("STEP 2: Extracting full content from each participant")
    print("="*60)
    
    batch_size = 50  # Save progress every 50 participants
    
    for i, profile_url in enumerate(all_profile_links):
        # Extract full page content
        participant_data = extract_full_page_content(profile_url, i + 1)
        all_profile_data.append(participant_data)
        
        # Save progress incrementally
        if (i + 1) % batch_size == 0 or (i + 1) == len(all_profile_links):
            save_data_incrementally(all_profile_data)
            print(f"🎉 Progress: {i + 1}/{len(all_profile_links)} participants processed")
        
        # Small delay to be respectful to the server
        time.sleep(1)
    
    # Final save
    print("\n" + "="*60)
    print("FINAL RESULTS")
    print("="*60)
    
    final_filename = f"circuitdigest_all_{len(all_profile_data)}_participants.xlsx"
    save_data_incrementally(all_profile_data, final_filename)
    
    print(f"✅ EXTRACTION COMPLETE!")
    print(f"📊 Total participants processed: {len(all_profile_data)}")
    print(f"📁 Data saved to: {final_filename}")
    print(f"🎯 Each row contains full page content from one participant")
    
    driver.quit()

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n⚠️ Extraction interrupted by user")
        if all_profile_data:
            save_data_incrementally(all_profile_data, "circuitdigest_partial_results.xlsx")
            print(f"💾 Partial results saved ({len(all_profile_data)} participants)")
        driver.quit()
    except Exception as e:
        print(f"\n❌ Fatal error: {e}")
        if all_profile_data:
            save_data_incrementally(all_profile_data, "circuitdigest_error_backup.xlsx")
            print(f"💾 Backup saved ({len(all_profile_data)} participants)")
        driver.quit()
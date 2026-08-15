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
        
        if not email or not password:
            print("❌ Empty credentials in file!")
            return False
        
        print(f"📧 Using email: {email[:3]}***@{email.split('@')[1] if '@' in email else 'unknown'}")
        
        # Navigate to login page
        driver.get("https://circuitdigest.com/user/login")
        time.sleep(5)
        
        # Wait for page to load and find login form
        try:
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
                # Try by ID or other attributes
                for field_id in ["edit-name", "edit-mail", "email", "username"]:
                    try:
                        email_field = driver.find_element(By.ID, field_id)
                        print(f"📧 Found email field with ID: {field_id}")
                        break
                    except:
                        continue
            
            if not email_field:
                print("❌ Could not find email field. Page structure may have changed.")
                return False
            
            # Enter email
            email_field.clear()
            email_field.send_keys(email)
            
            # Find password field
            password_field = None
            for field_name in ["pass", "password", "passwd"]:
                try:
                    password_field = driver.find_element(By.NAME, field_name)
                    print(f"🔒 Found password field with name: {field_name}")
                    break
                except:
                    continue
            
            if not password_field:
                for field_id in ["edit-pass", "edit-password", "password"]:
                    try:
                        password_field = driver.find_element(By.ID, field_id)
                        print(f"🔒 Found password field with ID: {field_id}")
                        break
                    except:
                        continue
            
            if not password_field:
                print("❌ Could not find password field.")
                return False
            
            # Enter password
            password_field.clear()
            password_field.send_keys(password)
            
            # Find and click login button
            login_button = None
            for button_id in ["edit-submit", "submit", "login-button"]:
                try:
                    login_button = driver.find_element(By.ID, button_id)
                    print(f"🔘 Found login button with ID: {button_id}")
                    break
                except:
                    continue
            
            if not login_button:
                # Try by button text
                try:
                    login_button = driver.find_element(By.XPATH, "//input[@type='submit']")
                    print("🔘 Found login button by type=submit")
                except:
                    try:
                        login_button = driver.find_element(By.XPATH, "//button[contains(text(), 'Log in') or contains(text(), 'Login') or contains(text(), 'Sign in')]")
                        print("🔘 Found login button by text")
                    except:
                        print("❌ Could not find login button.")
                        return False
            
            # Click login
            login_button.click()
            print("🔘 Login button clicked!")
            
            # Wait for login to process
            time.sleep(8)
            
            # Verify login success
            current_url = driver.current_url
            page_source = driver.page_source.lower()
            
            # Check for login success indicators
            if "login" in current_url.lower():
                print("⚠️  Still on login page - login may have failed")
                if "error" in page_source or "invalid" in page_source:
                    print("❌ Login failed - check credentials")
                    return False
            else:
                print(f"✅ Redirected to: {current_url}")
            
            # Look for user-specific elements that indicate successful login
            login_indicators = [
                "logout", "dashboard", "profile", "account", "welcome",
                "my account", "sign out", "user menu"
            ]
            
            login_success = any(indicator in page_source for indicator in login_indicators)
            
            if login_success:
                print("✅ Login successful! User elements detected.")
                return True
            else:
                print("⚠️  Login status unclear. Continuing anyway...")
                return True  # Continue optimistically
            
        except Exception as e:
            print(f"❌ Error during login process: {e}")
            return False
        
    except FileNotFoundError:
        print("❌ credentials.txt file not found!")
        return False
    except Exception as e:
        print(f"❌ Unexpected error during login: {e}")
        return False

# Setup browser with optimized settings
options = Options()
options.add_argument("--start-maximized")
options.add_argument("--disable-blink-features=AutomationControlled")
options.add_experimental_option("excludeSwitches", ["enable-automation"])
options.add_experimental_option('useAutomationExtension', False)

# Try to initialize Chrome with fallback options
driver = None
use_profile = True

# First attempt: Try with existing Chrome profile
if use_profile:
    try:
        print("🔐 Attempting to use existing Chrome profile for automatic login...")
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
        # Add arguments to avoid common issues
        fresh_options.add_argument("--no-sandbox")
        fresh_options.add_argument("--disable-dev-shm-usage")
        fresh_options.add_argument("--disable-gpu")
        fresh_options.add_argument("--remote-debugging-port=9222")
        
        driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=fresh_options)
        print("✅ Fresh Chrome session started successfully!")
        use_profile = False  # Remember we're using fresh session
        
    except Exception as e:
        print(f"❌ Failed to start Chrome: {e}")
        print("💡 Please make sure Chrome is installed and try closing any existing Chrome instances")
        exit(1)

driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")

# Initialize data storage
all_profile_data = []
participant_count = 0

def get_all_profile_links_from_page(page_url):
    """Extract all profile links from a single page"""
    print(f"\n🔍 Scanning page: {page_url}")
    driver.get(page_url)
    time.sleep(5)
    
    # Get all user profile links using BeautifulSoup to avoid stale elements
    profile_links = []
    
    try:
        # Use BeautifulSoup instead of selenium elements to avoid stale reference
        soup = BeautifulSoup(driver.page_source, "html.parser")
        
        # Find all links that contain '/user/' in href
        user_links = soup.find_all("a", href=True)
        
        for link in user_links:
            href = link.get("href")
            if href and "/user/" in href:
                # Make sure it's a full URL
                if href.startswith("/"):
                    href = "https://circuitdigest.com" + href
                elif not href.startswith("http"):
                    href = "https://circuitdigest.com/" + href
                
                if href not in profile_links:
                    profile_links.append(href)
        
        print(f"✓ Found {len(profile_links)} unique profile links")
        
        # Show first few links for verification
        if profile_links:
            print(f"📋 Sample links:")
            for i, link in enumerate(profile_links[:3]):
                print(f"   {i+1}. {link}")
        
    except Exception as e:
        print(f"❌ Error extracting links from page: {e}")
        profile_links = []
    
    return profile_links

def get_all_profiles_by_scrolling():
    """Load ALL participants by scrolling instead of fake pagination"""
    print("🖱️ Using scroll method to load all participants...")

    url = "https://circuitdigest.com/contest/smart-home-and-wearables-project-contest-2025/members/"
    print(f"🔗 Opening: {url}")
    driver.get(url)
    time.sleep(6)

    # Get initial page height
    last_height = driver.execute_script("return document.body.scrollHeight")
    print(f"📏 Initial page height: {last_height}")
    
    scroll_count = 0
    max_scrolls = 100  # Safety limit

    while scroll_count < max_scrolls:
        # Scroll to bottom
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        
        # Wait for new content to load
        time.sleep(4)
        
        # Check if page height increased (new content loaded)
        new_height = driver.execute_script("return document.body.scrollHeight")
        scroll_count += 1
        
        print(f"📏 Scroll #{scroll_count}: Page height {new_height} (was {last_height})")

        # If height didn't change, try a few more times to be sure
        if new_height == last_height:
            print("⏳ No height change detected. Trying a bit more...")
            
            # Try clicking "Load More" button if it exists
            try:
                load_more_buttons = driver.find_elements(By.XPATH, "//button[contains(text(), 'Load') or contains(text(), 'More') or contains(text(), 'Show')]")
                if load_more_buttons:
                    print("🔘 Found Load More button, clicking...")
                    load_more_buttons[0].click()
                    time.sleep(3)
                    new_height = driver.execute_script("return document.body.scrollHeight")
                    if new_height > last_height:
                        last_height = new_height
                        continue
            except Exception as e:
                print(f"🤷 No Load More button found: {e}")
            
            # Give it one more chance
            time.sleep(2)
            final_height = driver.execute_script("return document.body.scrollHeight")
            if final_height == new_height:
                print("✅ No more new participants loaded. Extraction complete.")
                break
            else:
                new_height = final_height

        last_height = new_height

    if scroll_count >= max_scrolls:
        print(f"⚠️ Reached maximum scroll limit ({max_scrolls}). Stopping.")

    print("✅ Scrolling completed. Extracting all profile links...")

    # Extract all profile links from the fully loaded page
    soup = BeautifulSoup(driver.page_source, "html.parser")
    links = []

    # Find all links that contain '/user/'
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

    print(f"🎯 Total unique participants found: {len(links)}")
    
    # Show sample links for verification
    if links:
        print("📋 Sample profile links:")
        for i, link in enumerate(links[:5]):
            print(f"   {i+1}. {link}")
    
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
        # Method 1: Get all text from body
        body = driver.find_element(By.TAG_NAME, "body")
        full_content = body.text
        
        # Method 2: Also get HTML content for backup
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
    
    # Step 0: Login to CircuitDigest for full access
    print("\n" + "="*60)
    print("STEP 0: Ensuring CircuitDigest Access")
    print("="*60)
    
    if use_profile:
        print("🔐 Using existing Chrome profile - should already be logged in")
        # Quick test to see if already logged in
        try:
            driver.get("https://circuitdigest.com/user")
            time.sleep(3)
            if "login" not in driver.current_url.lower():
                print("✅ Already logged in via Chrome profile!")
                login_success = True
            else:
                print("⚠️ Profile session expired, attempting manual login...")
                login_success = login_to_circuitdigest(driver)
        except:
            print("⚠️ Error checking profile session, attempting manual login...")
            login_success = login_to_circuitdigest(driver)
    else:
        print("🔑 Fresh browser session - performing manual login...")
        login_success = login_to_circuitdigest(driver)
    
    if not login_success:
        print("⚠️ Login failed, but continuing with scraping...")
        print("📝 Note: Some profile content may be limited without login")
    else:
        print("✅ Login successful! Full profile access enabled.")
    
    # Quick verification: Test access to a sample profile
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
    
    print("\n⏳ Waiting 5 seconds before starting profile discovery...")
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
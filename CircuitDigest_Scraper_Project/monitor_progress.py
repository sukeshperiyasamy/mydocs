import pandas as pd
import os
import time
from datetime import datetime

def monitor_progress():
    """Monitor the scraping progress"""
    files_to_check = [
        "circuitdigest_all_participants.xlsx",
        "circuitdigest_partial_results.xlsx", 
        "circuitdigest_error_backup.xlsx"
    ]
    
    print(f"🔍 Monitoring scraper progress at {datetime.now().strftime('%H:%M:%S')}")
    print("=" * 60)
    
    for filename in files_to_check:
        if os.path.exists(filename):
            try:
                df = pd.read_excel(filename)
                print(f"📊 {filename}: {len(df)} participants processed")
                if len(df) > 0:
                    latest_timestamp = df['Extraction_Timestamp'].iloc[-1]
                    print(f"   ⏰ Latest extraction: {latest_timestamp}")
                    
                    # Show content length distribution
                    avg_length = df['Content_Length'].mean()
                    max_length = df['Content_Length'].max()
                    min_length = df['Content_Length'].min()
                    print(f"   📄 Content: avg={avg_length:.0f}, max={max_length}, min={min_length} chars")
                print()
            except Exception as e:
                print(f"❌ Error reading {filename}: {e}\n")
        else:
            print(f"⚪ {filename}: Not found yet\n")

if __name__ == "__main__":
    monitor_progress()
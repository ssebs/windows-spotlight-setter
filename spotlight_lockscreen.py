#!/usr/bin/env python3
"""
Windows Spotlight Lock Screen Wallpaper Setter
Fetches a random wallpaper from windows10spotlight.com and sets it as the Windows lock screen.

Usage:
    python spotlight_lockscreen.py [--tag TAG] [--page PAGE]

Examples:
    python spotlight_lockscreen.py                    # Random from recent images
    python spotlight_lockscreen.py --tag landscape    # Random landscape image
    python spotlight_lockscreen.py --tag mountains    # Random mountains image
    python spotlight_lockscreen.py --page 5           # Random from page 5
"""

import argparse
import ctypes
import os
import random
import re
import shutil
import sys
import tempfile
import urllib.request
from pathlib import Path

# Windows Registry constants for lock screen
SPI_SETDESKWALLPAPER = 0x0014
SPIF_UPDATEINIFILE = 0x01
SPIF_SENDCHANGE = 0x02


def fetch_page(url: str) -> str:
    """Fetch HTML content from a URL."""
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read().decode("utf-8")


def get_max_pages(html: str) -> int:
    """Extract the maximum page number from pagination."""
    # Look for pagination like: 1 2 3 … 1,261
    match = re.search(r'/page/(\d+(?:,\d+)*)"[^>]*>\s*Next', html)
    if match:
        # Get the highest page number before "Next"
        pages = re.findall(r'/page/(\d+(?:,\d+)*)"', html)
        if pages:
            return max(int(p.replace(",", "")) for p in pages)
    return 1


def get_image_links_from_page(html: str) -> list[str]:
    """Extract individual image page URLs from a listing page."""
    # Pattern matches: https://windows10spotlight.com/images/XXXXX
    pattern = r'https://windows10spotlight\.com/images/(\d+)'
    matches = re.findall(pattern, html)
    return [f"https://windows10spotlight.com/images/{m}" for m in set(matches)]


def get_full_resolution_image_url(image_page_html: str) -> str | None:
    """Extract the full resolution image URL from an individual image page."""
    # Look for the full resolution image URL (without -1024x576 suffix)
    # Pattern: https://windows10spotlight.com/wp-content/uploads/YYYY/MM/hash.jpg
    pattern = r'(https://windows10spotlight\.com/wp-content/uploads/\d{4}/\d{2}/[a-f0-9]+\.jpg)'
    matches = re.findall(pattern, image_page_html)
    
    if matches:
        # Filter out thumbnail versions (those with dimensions like -1024x576)
        full_res = [m for m in matches if not re.search(r'-\d+x\d+\.jpg$', m)]
        if full_res:
            return full_res[0]
        # If no full res found, try to convert thumbnail to full res
        for match in matches:
            clean_url = re.sub(r'-\d+x\d+\.jpg$', '.jpg', match)
            return clean_url
    return None


def download_image(url: str, dest_path: str) -> bool:
    """Download an image to the specified path."""
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    request = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            with open(dest_path, "wb") as f:
                shutil.copyfileobj(response, f)
        return True
    except Exception as e:
        print(f"Error downloading image: {e}")
        return False


def set_lock_screen_wallpaper(image_path: str) -> bool:
    """
    Set the Windows lock screen wallpaper.
    
    This uses the Windows registry to set the lock screen image.
    Requires the image to be copied to a specific location.
    """
    try:
        import winreg
        
        # Ensure image path is absolute
        image_path = os.path.abspath(image_path)
        
        if not os.path.exists(image_path):
            print(f"Image file not found: {image_path}")
            return False
        
        # Copy to Windows lock screen location
        lock_screen_dir = os.path.join(
            os.environ.get("PROGRAMDATA", r"C:\ProgramData"),
            "Microsoft", "Windows", "SystemData", "S-1-5-18", "ReadOnly", "LockScreen_Z"
        )
        
        # Alternative: Use the personalization settings via registry
        # This method works more reliably
        
        # Copy image to a permanent location in user's AppData
        app_data = os.environ.get("LOCALAPPDATA", os.path.expanduser("~\\AppData\\Local"))
        wallpaper_dir = os.path.join(app_data, "SpotlightWallpapers")
        os.makedirs(wallpaper_dir, exist_ok=True)
        
        dest_path = os.path.join(wallpaper_dir, "lockscreen.jpg")
        shutil.copy2(image_path, dest_path)
        
        # Set lock screen via registry
        key_path = r"SOFTWARE\Microsoft\Windows\CurrentVersion\PersonalizationCSP"
        
        try:
            key = winreg.CreateKeyEx(winreg.HKEY_LOCAL_MACHINE, key_path, 0, winreg.KEY_ALL_ACCESS)
            winreg.SetValueEx(key, "LockScreenImagePath", 0, winreg.REG_SZ, dest_path)
            winreg.SetValueEx(key, "LockScreenImageUrl", 0, winreg.REG_SZ, dest_path)
            winreg.SetValueEx(key, "LockScreenImageStatus", 0, winreg.REG_DWORD, 1)
            winreg.CloseKey(key)
            print(f"Lock screen set successfully via PersonalizationCSP!")
            return True
        except PermissionError:
            print("Note: Registry method requires admin privileges.")
            print("Trying alternative method...")
        
        # Alternative: Use the ContentDeliveryManager approach
        # This modifies the user's lock screen settings
        user_key_path = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Lock Screen"
        try:
            key = winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, user_key_path, 0, winreg.KEY_ALL_ACCESS)
            winreg.SetValueEx(key, "SlideshowEnabled", 0, winreg.REG_DWORD, 0)
            winreg.CloseKey(key)
        except Exception:
            pass
        
        # Set via Creative folder method
        creative_key = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Lock Screen\Creative"
        try:
            key = winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, creative_key, 0, winreg.KEY_ALL_ACCESS)
            winreg.SetValueEx(key, "LockImageFlags", 0, winreg.REG_DWORD, 0)
            winreg.SetValueEx(key, "PortraitAssetPath", 0, winreg.REG_SZ, dest_path)
            winreg.SetValueEx(key, "LandscapeAssetPath", 0, winreg.REG_SZ, dest_path)
            winreg.SetValueEx(key, "HotspotImageFolderPath", 0, winreg.REG_SZ, wallpaper_dir)
            winreg.CloseKey(key)
            print(f"Lock screen image configured!")
            print(f"Image saved to: {dest_path}")
            return True
        except Exception as e:
            print(f"Registry error: {e}")
        
        # Last resort: Just save the file and provide instructions
        print(f"\nImage downloaded to: {dest_path}")
        print("\nTo set as lock screen manually:")
        print("1. Right-click the image file")
        print("2. Select 'Set as Lock Screen'")
        print("\nOr go to Settings > Personalization > Lock Screen")
        return True
        
    except ImportError:
        print("winreg module not available (not running on Windows)")
        return False
    except Exception as e:
        print(f"Error setting lock screen: {e}")
        return False


def set_lock_screen_powershell(image_path: str) -> bool:
    """Set lock screen using external PowerShell script."""
    import subprocess
    
    image_path = os.path.abspath(image_path)
    
    # Copy to permanent location first
    app_data = os.environ.get("LOCALAPPDATA", os.path.expanduser("~\\AppData\\Local"))
    wallpaper_dir = os.path.join(app_data, "SpotlightWallpapers")
    os.makedirs(wallpaper_dir, exist_ok=True)
    dest_path = os.path.join(wallpaper_dir, "lockscreen.jpg")
    shutil.copy2(image_path, dest_path)
    
    # Find the PowerShell script next to this Python script
    script_dir = os.path.dirname(os.path.abspath(__file__))
    ps_script_path = os.path.join(script_dir, "set_lockscreen.ps1")
    
    if not os.path.exists(ps_script_path):
        print(f"PowerShell script not found: {ps_script_path}")
        return False
    
    try:
        result = subprocess.run(
            ["powershell", "-ExecutionPolicy", "Bypass", "-File", ps_script_path, dest_path],
            capture_output=True,
            text=True
        )
        print(result.stdout)
        if result.stderr:
            print(result.stderr)
        return result.returncode == 0
    except Exception as e:
        print(f"PowerShell error: {e}")
        return False


def main():
    parser = argparse.ArgumentParser(
        description="Fetch a random Windows Spotlight wallpaper and set it as lock screen"
    )
    parser.add_argument(
        "--tag",
        type=str,
        default=None,
        help="Filter by tag (e.g., landscape, mountains, sunset, beach)"
    )
    parser.add_argument(
        "--page",
        type=int,
        default=None,
        help="Specific page number to fetch from (random page if not specified)"
    )
    parser.add_argument(
        "--max-page",
        type=int,
        default=100,
        help="Maximum page number to consider for random selection (default: 100)"
    )
    parser.add_argument(
        "--output",
        type=str,
        default=None,
        help="Save image to this path instead of setting as lock screen"
    )
    parser.add_argument(
        "--save-copy",
        type=str,
        default="./pics",
        help="Save a copy of the image to this directory (default: ./pics)"
    )
    parser.add_argument(
        "--no-save-copy",
        action="store_true",
        help="Don't save a copy to the pics folder"
    )
    parser.add_argument(
        "--list-tags",
        action="store_true",
        help="List available tags and exit"
    )
    
    args = parser.parse_args()
    
    # Popular tags for reference
    popular_tags = [
        "aerial-view", "animals", "architecture", "autumn", "beach", "birds",
        "bridge", "canyon", "castle", "city", "cityscape", "cliff", "clouds",
        "coast", "coastline", "dawn", "desert", "dusk", "field", "flowers",
        "fog", "forest", "grass", "hill", "horizon", "ice", "island", "lake",
        "landmark", "landscape", "lighthouse", "morning", "mountain", "mountains",
        "national-park", "nature", "night", "ocean", "outdoors", "park",
        "reflection", "river", "road", "rock", "rocks", "sand", "scenery",
        "sea", "seascape", "sky", "snow", "springtime", "stars", "summer",
        "sun", "sunlight", "sunrise", "sunset", "tree", "trees", "twilight",
        "valley", "village", "water", "waterfall", "wildlife", "winter"
    ]
    
    if args.list_tags:
        print("Available tags:")
        for i, tag in enumerate(popular_tags, 1):
            print(f"  {tag}")
        return
    
    # Build the base URL
    if args.tag:
        base_url = f"https://windows10spotlight.com/tag/{args.tag}"
    else:
        base_url = "https://windows10spotlight.com"
    
    print(f"Fetching from: {base_url}")
    
    # Fetch the listing page
    try:
        if args.page:
            page_num = args.page
        else:
            # First, get the main page to find max pages
            html = fetch_page(base_url)
            max_pages = min(get_max_pages(html), args.max_page)
            page_num = random.randint(1, max(1, max_pages))
        
        # Fetch the selected page
        if page_num > 1:
            page_url = f"{base_url}/page/{page_num}"
        else:
            page_url = base_url
        
        print(f"Fetching page {page_num}...")
        html = fetch_page(page_url)
        
    except Exception as e:
        print(f"Error fetching listing page: {e}")
        sys.exit(1)
    
    # Get image links from the page
    image_links = get_image_links_from_page(html)
    
    if not image_links:
        print("No images found on this page!")
        sys.exit(1)
    
    print(f"Found {len(image_links)} images on page {page_num}")
    
    # Select a random image
    random.shuffle(image_links)
    
    for image_page_url in image_links:
        print(f"Fetching image page: {image_page_url}")
        
        try:
            image_html = fetch_page(image_page_url)
            image_url = get_full_resolution_image_url(image_html)
            
            if not image_url:
                print("Could not find full resolution image URL, trying next...")
                continue
            
            print(f"Found image: {image_url}")
            
            # Download the image
            if args.output:
                dest_path = args.output
            else:
                # Use temp file
                temp_dir = tempfile.gettempdir()
                dest_path = os.path.join(temp_dir, "spotlight_wallpaper.jpg")
            
            print(f"Downloading to: {dest_path}")
            
            if not download_image(image_url, dest_path):
                print("Download failed, trying next...")
                continue
            
            print("Download complete!")
            
            # Save a copy to pics folder if requested
            if not args.no_save_copy and not args.output:
                pics_dir = args.save_copy
                os.makedirs(pics_dir, exist_ok=True)
                # Use the original filename from the URL
                filename = os.path.basename(image_url)
                copy_path = os.path.join(pics_dir, filename)
                shutil.copy2(dest_path, copy_path)
                print(f"Saved copy to: {copy_path}")
            
            # Set as lock screen or just save
            if args.output:
                print(f"Image saved to: {args.output}")
            else:
                # Try PowerShell method first (more reliable)
                if sys.platform == "win32":
                    print("Setting as lock screen...")
                    if not set_lock_screen_powershell(dest_path):
                        # Fallback to registry method
                        set_lock_screen_wallpaper(dest_path)
                else:
                    print("Note: Lock screen setting only works on Windows")
                    print(f"Image saved to: {dest_path}")
            
            print("\nDone!")
            return
            
        except Exception as e:
            print(f"Error processing image: {e}")
            continue
    
    print("Failed to process any images!")
    sys.exit(1)


if __name__ == "__main__":
    main()
#!/usr/bin/env python3
"""
Windows Spotlight Lock Screen Wallpaper Setter
Fetches a random wallpaper from windows10spotlight.com and sets it as the Windows lock screen.

Usage:
    python spotlight_lockscreen.py [--tag TAG] [--page NUM] [--page-range MIN MAX] [--no-save-copy]

Examples:
    python spotlight_lockscreen.py                      # Random image from pages 1-1261
    python spotlight_lockscreen.py --tag landscape      # Random landscape image
    python spotlight_lockscreen.py --page 5             # From specific page
    python spotlight_lockscreen.py --page-range 1 100   # Random from pages 1-100
    python spotlight_lockscreen.py --no-save-copy       # Don't save to ./pics
"""

import argparse
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request

USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
BASE_URL = "https://windows10spotlight.com"
MAX_PAGE = 1261


def fetch_page(url: str) -> str:
    """Fetch HTML content from a URL."""
    headers = {"User-Agent": USER_AGENT}
    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read().decode("utf-8")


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
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            with open(dest_path, "wb") as f:
                shutil.copyfileobj(response, f)
        return True
    except Exception as e:
        print(f"Error downloading image: {e}")
        return False


def set_lock_screen_powershell(image_path: str) -> bool:
    """Set lock screen using external PowerShell script."""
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
    parser.add_argument("--tag", type=str, help="Filter by tag (e.g., landscape, mountains)")
    parser.add_argument("--page", type=int, help="Specific page number")
    parser.add_argument("--page-range", type=int, nargs=2, default=[1, MAX_PAGE], metavar=("MIN", "MAX"),
                        help=f"Random page range (default: 1 {MAX_PAGE})")
    parser.add_argument("--no-save-copy", action="store_true", help="Don't save to ./pics")
    args = parser.parse_args()

    # Build URL
    base_url = f"{BASE_URL}/tag/{args.tag}" if args.tag else BASE_URL
    page_num = args.page if args.page else random.randint(args.page_range[0], args.page_range[1])
    page_url = f"{base_url}/page/{page_num}" if page_num > 1 else base_url

    print(f"Fetching page {page_num} from: {base_url}")

    # Fetch page and get image links
    try:
        html = fetch_page(page_url)
    except Exception as e:
        print(f"Error fetching page: {e}")
        sys.exit(1)

    image_links = get_image_links_from_page(html)
    if not image_links:
        print("No images found on this page!")
        sys.exit(1)

    print(f"Found {len(image_links)} images")

    # Pick random image and get full resolution URL
    image_page_url = random.choice(image_links)
    print(f"Fetching: {image_page_url}")

    try:
        image_html = fetch_page(image_page_url)
        image_url = get_full_resolution_image_url(image_html)
    except Exception as e:
        print(f"Error fetching image page: {e}")
        sys.exit(1)

    if not image_url:
        print("Could not find full resolution image URL")
        sys.exit(1)

    print(f"Downloading: {image_url}")

    # Download to temp
    temp_path = os.path.join(tempfile.gettempdir(), "spotlight_wallpaper.jpg")
    if not download_image(image_url, temp_path):
        print("Download failed!")
        sys.exit(1)

    # Save copy to ./pics
    if not args.no_save_copy:
        pics_dir = "./pics"
        os.makedirs(pics_dir, exist_ok=True)
        filename = os.path.basename(image_url)
        copy_path = os.path.join(pics_dir, filename)
        shutil.copy2(temp_path, copy_path)
        print(f"Saved to: {copy_path}")

    # Set lock screen via PowerShell
    print("Setting lock screen...")
    if not set_lock_screen_powershell(temp_path):
        print("Failed to set lock screen!")
        sys.exit(1)

    print("Done!")


if __name__ == "__main__":
    main()
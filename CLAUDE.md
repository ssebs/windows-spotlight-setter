# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Windows utility that fetches random wallpapers from windows10spotlight.com and sets them as the Windows lock screen. Pure Python with no external dependencies beyond the standard library.

## Running the Script

```bash
# Basic usage - random image from pages 1-1261
python spotlight_lockscreen.py

# Filter by tag
python spotlight_lockscreen.py --tag landscape
python spotlight_lockscreen.py --tag mountains

# From specific page
python spotlight_lockscreen.py --page 5

# Random from custom page range
python spotlight_lockscreen.py --page-range 1 100

# Don't save copy to ./pics
python spotlight_lockscreen.py --no-save-copy
```

Quick run via batch file (auto-elevates to admin):
```bash
set_spotlight_lockscreen.cmd
```

## Architecture

**spotlight_lockscreen.py** - Main script with all logic:
- Web scraping: `fetch_page()`, `get_image_links_from_page()`, `get_full_resolution_image_url()`
- Image handling: `download_image()`
- Lock screen setting: `set_lock_screen_powershell()` (calls PowerShell script)
- Constants: `USER_AGENT`, `BASE_URL`, `MAX_PAGE` (1261)

**set_lockscreen.ps1** - PowerShell helper for lock screen setting:
- Method 1: PersonalizationCSP registry (requires admin, most reliable) + gpupdate refresh
- Method 2: User-level Lock Screen\Creative registry keys
- Method 3: Disable Windows Spotlight and set static image

**set_spotlight_lockscreen.cmd** - Batch launcher that auto-elevates to admin via VBScript UAC prompt.

## Lock Screen Setting Flow

1. Python downloads image to temp location
2. Copies to `%LOCALAPPDATA%\SpotlightWallpapers\lockscreen.jpg`
3. Calls PowerShell script which sets registry keys
4. Runs `gpupdate /force` to apply changes immediately
5. Provides manual instructions as last resort

## Key Registry Paths

- `HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\PersonalizationCSP` (admin)
- `HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\Lock Screen\Creative` (user)
- `HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\ContentDeliveryManager` (spotlight settings)

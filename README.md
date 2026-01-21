# windows-spotlight-setter

Windows Spotlight not working? This script fetches random wallpapers from [windows10spotlight.com](https://windows10spotlight.com) and sets them as your lock screen.

Pure Python, no dependencies.

## Quick Start

Double-click `run.cmd` - it auto-elevates to admin and sets a random lock screen image.

## Usage

```bash
python spotlight_lockscreen.py                      # Random image
python spotlight_lockscreen.py --tag landscape      # Filter by tag
python spotlight_lockscreen.py --tag mountains
python spotlight_lockscreen.py --page 5             # Specific page
python spotlight_lockscreen.py --page-range 1 100   # Custom range
python spotlight_lockscreen.py --no-save-copy       # Don't save to ./pics
```

Images are saved to `./pics` by default.

## Run on Startup

1. Right-click `run.cmd` → **Create shortcut**
2. Press `Win+R`, type `shell:startup`, press Enter
3. Move the shortcut to the Startup folder

Now you'll get a fresh lock screen image every time you log in.

## Requirements

- Windows 10/11
- Python 3.10+
- Admin privileges (for setting lock screen via registry)

## License

[Apache License 2.0](./LICENSE)

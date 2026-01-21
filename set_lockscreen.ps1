<#
.SYNOPSIS
    Sets the Windows lock screen wallpaper.

.DESCRIPTION
    Attempts to set the lock screen image using PersonalizationCSP (admin) 
    or falls back to user-level registry keys.

.PARAMETER ImagePath
    Full path to the image file to set as lock screen.

.EXAMPLE
    .\set_lockscreen.ps1 "C:\Users\Me\Pictures\wallpaper.jpg"
#>

param(
    [Parameter(Mandatory=$true, Position=0)]
    [string]$ImagePath
)

$ErrorActionPreference = "Stop"

# Validate image exists
if (!(Test-Path $ImagePath)) {
    Write-Error "Image not found: $ImagePath"
    exit 1
}

$ImagePath = (Resolve-Path $ImagePath).Path
Write-Host "Setting lock screen to: $ImagePath"

# Check if running as admin
$isAdmin = ([Security.Principal.WindowsPrincipal] [Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)

# Method 1: PersonalizationCSP (requires admin, most reliable)
if ($isAdmin) {
    try {
        $RegPath = "HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\PersonalizationCSP"
        if (!(Test-Path $RegPath)) {
            New-Item -Path $RegPath -Force | Out-Null
        }
        Set-ItemProperty -Path $RegPath -Name "LockScreenImagePath" -Value $ImagePath -Type String -Force
        Set-ItemProperty -Path $RegPath -Name "LockScreenImageUrl" -Value $ImagePath -Type String -Force
        Set-ItemProperty -Path $RegPath -Name "LockScreenImageStatus" -Value 1 -Type DWord -Force

        # Force policy refresh so Windows picks up the change immediately
        $null = & gpupdate /target:computer /force 2>&1

        Write-Host "Lock screen set successfully via PersonalizationCSP!"
        exit 0
    } catch {
        Write-Host "PersonalizationCSP method failed: $_"
    }
} else {
    Write-Host "Not running as admin, skipping HKLM method..."
}

# Method 2: User-level registry (Lock Screen\Creative)
try {
    $UserRegPath = "HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\Lock Screen\Creative"
    if (!(Test-Path $UserRegPath)) {
        New-Item -Path $UserRegPath -Force | Out-Null
    }
    Set-ItemProperty -Path $UserRegPath -Name "LandscapeAssetPath" -Value $ImagePath -Type String -Force
    Set-ItemProperty -Path $UserRegPath -Name "PortraitAssetPath" -Value $ImagePath -Type String -Force
    Set-ItemProperty -Path $UserRegPath -Name "LockImageFlags" -Value 0 -Type DWord -Force
    Write-Host "Lock screen configured via Creative registry!"
    Write-Host "(May require sign-out to take effect)"
    exit 0
} catch {
    Write-Host "Creative method failed: $_"
}

# Method 3: Disable Windows Spotlight and set static image
try {
    $ContentDelivery = "HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\ContentDeliveryManager"
    if (Test-Path $ContentDelivery) {
        Set-ItemProperty -Path $ContentDelivery -Name "RotatingLockScreenEnabled" -Value 0 -Type DWord -Force -ErrorAction SilentlyContinue
        Set-ItemProperty -Path $ContentDelivery -Name "RotatingLockScreenOverlayEnabled" -Value 0 -Type DWord -Force -ErrorAction SilentlyContinue
    }
    
    $LockScreenPath = "HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\Lock Screen"
    if (!(Test-Path $LockScreenPath)) {
        New-Item -Path $LockScreenPath -Force | Out-Null
    }
    Set-ItemProperty -Path $LockScreenPath -Name "SlideshowEnabled" -Value 0 -Type DWord -Force
    Write-Host "Disabled slideshow/spotlight, static image should now work."
    exit 0
} catch {
    Write-Host "ContentDelivery method failed: $_"
}

Write-Host ""
Write-Host "Automatic methods failed. To set manually:"
Write-Host "1. Right-click the image -> 'Set as Lock Screen'"
Write-Host "2. Or: Settings > Personalization > Lock Screen > Browse"
Write-Host ""
Write-Host "Image location: $ImagePath"
exit 1
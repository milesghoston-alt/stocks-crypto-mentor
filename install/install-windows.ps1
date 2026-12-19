# Stocks and Crypto Mentor - Windows installer (no admin needed for the app itself).
# This script installs the app under %LOCALAPPDATA%\StocksCryptoMentor, creates
# Desktop and Start Menu shortcuts, and starts the mentor. User data is kept
# in the separate "data" folder, so reinstalling or updating never erases it.

$ErrorActionPreference = "Stop"
$SourceDir = Split-Path -Parent $PSScriptRoot
$InstallRoot = Join-Path $env:LOCALAPPDATA "StocksCryptoMentor"
$AppDir = Join-Path $InstallRoot "app"
$StageDir = Join-Path $InstallRoot "app.new"
$DataDir = Join-Path $InstallRoot "data"
$PythonUrl = "https://www.python.org/downloads/windows/"

function Get-PythonCandidates {
    $candidates = @()
    $pyCmd = Get-Command py -ErrorAction SilentlyContinue
    if ($pyCmd) {
        $candidates += [pscustomobject]@{ Exe = $pyCmd.Source; Prefix = "-3" }
    }
    $pythonCmd = Get-Command python -ErrorAction SilentlyContinue
    if ($pythonCmd) {
        $candidates += [pscustomobject]@{ Exe = $pythonCmd.Source; Prefix = "" }
    }
    $roots = @(
        (Join-Path $env:LOCALAPPDATA "Programs\Python"),
        (Join-Path $env:ProgramFiles "Python")
    )
    foreach ($root in $roots) {
        if (Test-Path $root) {
            Get-ChildItem -Path $root -Filter "python.exe" -Recurse -ErrorAction SilentlyContinue | ForEach-Object {
                $candidates += [pscustomobject]@{ Exe = $_.FullName; Prefix = "" }
            }
        }
    }
    return $candidates
}

function Find-Python {
    $code = "import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)"
    foreach ($cand in @(Get-PythonCandidates)) {
        try {
            if ($cand.Prefix) {
                & $cand.Exe $cand.Prefix -c $code 2>$null | Out-Null
            } else {
                & $cand.Exe -c $code 2>$null | Out-Null
            }
            if ($LASTEXITCODE -eq 0) {
                return $cand
            }
        } catch {
            # Try the next candidate.
        }
    }
    return $null
}

function Refresh-Path {
    $machine = [Environment]::GetEnvironmentVariable("Path", "Machine")
    $user = [Environment]::GetEnvironmentVariable("Path", "User")
    $env:Path = "$machine;$user"
}

function Stop-WithMessage($message) {
    Write-Host ""
    Write-Host $message
    Write-Host ""
    exit 1
}

Write-Host ""
Write-Host "============================================================"
Write-Host "  Stocks and Crypto Mentor - Windows installer"
Write-Host "============================================================"
Write-Host ""

$required = @("mentor.py", "VERSION", "mentor", "knowledge", "training_data")
foreach ($item in $required) {
    if (-not (Test-Path (Join-Path $SourceDir $item))) {
        Stop-WithMessage "Installer files are missing ($item). Unzip the whole folder and run Install-Windows.bat from inside it."
    }
}

$Py = Find-Python
if (-not $Py) {
    $winget = Get-Command winget -ErrorAction SilentlyContinue
    if ($winget) {
        Write-Host "Python 3.10 or newer is needed. Installing Python 3.12 for you now."
        Write-Host "This is free. If Windows asks for permission, choose Yes."
        Write-Host ""
        try {
            & winget install --id Python.Python.3.12 -e --source winget --scope user --accept-package-agreements --accept-source-agreements --disable-interactivity
        } catch {
            Write-Host "The automatic Python install did not finish. I will check for Python again."
        }
        Refresh-Path
        Start-Sleep -Seconds 2
        $Py = Find-Python
    }
}

if (-not $Py) {
    Write-Host "I could not find or install Python automatically."
    Write-Host ""
    Write-Host "Please do this:"
    Write-Host "  1. Open https://www.python.org/downloads/windows/ in your browser."
    Write-Host "  2. Download and run the latest Python 3 installer."
    Write-Host "  3. On the first screen, tick 'Add python.exe to PATH'."
    Write-Host "  4. Run Install-Windows.bat again."
    Write-Host ""
    try { Start-Process $PythonUrl } catch { }
    exit 1
}

Write-Host "Using Python: $($Py.Exe)"
Write-Host "Installing to: $InstallRoot"
Write-Host ""

New-Item -ItemType Directory -Force -Path $InstallRoot | Out-Null
New-Item -ItemType Directory -Force -Path $DataDir | Out-Null

if (Test-Path $StageDir) {
    Remove-Item -Recurse -Force $StageDir
}
New-Item -ItemType Directory -Force -Path $StageDir | Out-Null

$copyItems = @("mentor.py", "mentor", "knowledge", "training_data", "VERSION", "README.md", "INSTALL-GUIDE.md", "TRAINING-REPORT.md", "LICENSE")
foreach ($item in $copyItems) {
    $from = Join-Path $SourceDir $item
    if (Test-Path $from) {
        Copy-Item -Path $from -Destination $StageDir -Recurse -Force
    }
}

Write-Host "Checking the installation..."
try {
    if ($Py.Prefix) {
        $versionOutput = & $Py.Exe $Py.Prefix (Join-Path $StageDir "mentor.py") --version 2>&1
    } else {
        $versionOutput = & $Py.Exe (Join-Path $StageDir "mentor.py") --version 2>&1
    }
    $versionCode = $LASTEXITCODE
} catch {
    $versionCode = 1
    $versionOutput = $_.Exception.Message
}
if ($versionCode -ne 0) {
    Remove-Item -Recurse -Force $StageDir -ErrorAction SilentlyContinue
    Stop-WithMessage "The installation check failed: $versionOutput"
}
Write-Host "Check passed: $versionOutput"
Write-Host ""

if (Test-Path $AppDir) {
    Remove-Item -Recurse -Force $AppDir
}
Move-Item -Path $StageDir -Destination $AppDir

# Launcher that works from any location (Desktop or Start Menu).
if ($Py.Prefix) {
    $pyLine = '"' + $Py.Exe + '" ' + $Py.Prefix
} else {
    $pyLine = '"' + $Py.Exe + '"'
}
$launcherText = @"
@echo off
title Stocks and Crypto Mentor
cd /d "%LOCALAPPDATA%\StocksCryptoMentor"
$pyLine "%LOCALAPPDATA%\StocksCryptoMentor\app\mentor.py"
if errorlevel 1 pause
"@
$Launcher = Join-Path $InstallRoot "Start Stocks Crypto Mentor.cmd"
Set-Content -Path $Launcher -Value $launcherText -Encoding ASCII

$desktop = [Environment]::GetFolderPath("Desktop")
if ($desktop -and (Test-Path $desktop)) {
    Copy-Item -Path $Launcher -Destination (Join-Path $desktop "Stocks Crypto Mentor.cmd") -Force
}
$startMenuDir = Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs"
if (Test-Path $startMenuDir) {
    Copy-Item -Path $Launcher -Destination (Join-Path $startMenuDir "Stocks Crypto Mentor.cmd") -Force
}

# Keep the data folder intact; only make sure it exists.
New-Item -ItemType Directory -Force -Path $DataDir | Out-Null

Write-Host "Installed successfully."
Write-Host "Next time, double-click 'Stocks Crypto Mentor' on your Desktop or in the Start Menu."
Write-Host "The mentor will open in a new window now."
Write-Host ""
Start-Process -FilePath $Launcher
exit 0

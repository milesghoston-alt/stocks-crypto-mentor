#!/bin/bash
# Stocks and Crypto Mentor - Mac installer.
# Installs to ~/.stocks-crypto-mentor and puts a launcher on your Desktop.
# User data lives in ~/.stocks-crypto-mentor/data, separate from the app.

set -u

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
INSTALL_ROOT="$HOME/.stocks-crypto-mentor"
APP_DIR="$INSTALL_ROOT/app"
STAGE_DIR="$INSTALL_ROOT/app.new"
DATA_DIR="$INSTALL_ROOT/data"
PYTHON_PKG_URL="https://www.python.org/ftp/python/3.12.10/python-3.12.10-macos11.pkg"
DESKTOP="$HOME/Desktop"
DESKTOP_LAUNCHER="$DESKTOP/Stocks Crypto Mentor.command"

pause_and_exit() {
    echo ""
    read -r -p "Press Return to close this window..." _
    exit "$1"
}

find_python() {
    local cand
    for cand in python3 \
        /Library/Frameworks/Python.framework/Versions/Current/bin/python3 \
        /Library/Frameworks/Python.framework/Versions/3.12/bin/python3 \
        /opt/homebrew/bin/python3 \
        /usr/local/bin/python3; do
        if command -v "$cand" >/dev/null 2>&1; then
            if "$cand" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3,10) else 1)' >/dev/null 2>&1; then
                command -v "$cand"
                return 0
            fi
        fi
    done
    return 1
}

echo ""
echo "============================================================"
echo "  Stocks and Crypto Mentor - Mac installer"
echo "============================================================"
echo ""

for item in mentor.py VERSION mentor knowledge training_data; do
    if [ ! -e "$SCRIPT_DIR/$item" ]; then
        echo "Installer files are missing ($item)."
        echo "Unzip the whole folder first, then double-click Install-Mac.command from inside it."
        pause_and_exit 1
    fi
done

PY="$(find_python || true)"
if [ -z "$PY" ]; then
    echo "Python 3.10 or newer is needed. I will install the official free Python 3.12 package from python.org."
    if [ "$(uname -s)" != "Darwin" ]; then
        echo "Please install Python 3.10 or newer, then run this installer again."
        pause_and_exit 1
    fi
    PKG="/tmp/stocks-crypto-mentor-python.pkg"
    echo "Downloading Python (about 46 MB)..."
    if ! curl -L --fail --retry 2 --progress-bar -o "$PKG" "$PYTHON_PKG_URL"; then
        rm -f "$PKG"
        echo ""
        echo "The download failed. Check your internet connection, or install Python from https://www.python.org/downloads/macos/ and run this installer again."
        pause_and_exit 1
    fi
    echo ""
    echo "macOS will ask for your password to install Python. This is the official python.org package."
    if ! sudo installer -pkg "$PKG" -target /; then
        rm -f "$PKG"
        echo ""
        echo "Python was not installed. Install it from https://www.python.org/downloads/macos/ and run this installer again."
        pause_and_exit 1
    fi
    rm -f "$PKG"
    PY="$(find_python || true)"
fi

if [ -z "$PY" ]; then
    echo "I could not find Python after installing it."
    echo "Install Python 3.10 or newer from https://www.python.org/downloads/macos/ and run this installer again."
    pause_and_exit 1
fi

echo "Using Python: $PY"
echo "Installing to: $INSTALL_ROOT"
echo ""

mkdir -p "$INSTALL_ROOT" "$DATA_DIR" "$STAGE_DIR"
for item in mentor.py mentor knowledge training_data VERSION README.md INSTALL-GUIDE.md TRAINING-REPORT.md LICENSE; do
    if [ -e "$SCRIPT_DIR/$item" ]; then
        rm -rf "$STAGE_DIR/$item"
        cp -R "$SCRIPT_DIR/$item" "$STAGE_DIR/"
    fi
done

echo "Checking the installation..."
if ! "$PY" "$STAGE_DIR/mentor.py" --version; then
    rm -rf "$STAGE_DIR"
    echo "The installation check failed. Nothing was changed."
    pause_and_exit 1
fi
echo ""

rm -rf "$APP_DIR"
mv "$STAGE_DIR" "$APP_DIR"

# Launcher in the install folder.
LAUNCHER="$INSTALL_ROOT/Start Mentor.command"
cat > "$LAUNCHER" <<EOF
#!/bin/bash
cd "$INSTALL_ROOT" || exit 1
exec "$PY" "$APP_DIR/mentor.py"
EOF
chmod +x "$LAUNCHER"

# Desktop launcher. Use the Desktop path from the system when available.
if [ "$(uname -s)" = "Darwin" ]; then
    SYSTEM_DESKTOP="$(osascript -e 'tell application "Finder" to get POSIX path of (path to desktop folder)' 2>/dev/null | sed 's:/$::')"
    if [ -n "$SYSTEM_DESKTOP" ] && [ -d "$SYSTEM_DESKTOP" ]; then
        DESKTOP="$SYSTEM_DESKTOP"
        DESKTOP_LAUNCHER="$DESKTOP/Stocks Crypto Mentor.command"
    fi
fi
if [ -d "$DESKTOP" ]; then
    cat > "$DESKTOP_LAUNCHER" <<EOF
#!/bin/bash
cd "$INSTALL_ROOT" || exit 1
exec "$PY" "$APP_DIR/mentor.py"
EOF
    chmod +x "$DESKTOP_LAUNCHER"
fi

echo "Installed successfully."
echo "Next time, double-click 'Stocks Crypto Mentor' on your Desktop."
if [ -d "$DESKTOP" ]; then
    echo "(If macOS says it cannot open a file from the internet: right-click the Desktop launcher, choose Open, then Open again.)"
fi
echo ""

if [ "${STOCKS_MENTOR_NO_LAUNCH:-}" = "1" ]; then
    exit 0
fi

echo "Starting Stocks and Crypto Mentor..."
exec "$PY" "$APP_DIR/mentor.py"

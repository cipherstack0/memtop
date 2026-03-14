#!/bin/bash
# memtop installer
# Places memtop in /usr/local/bin so you can run it from anywhere.

set -e

INSTALL_DIR="/usr/local/bin"
SCRIPT_NAME="memtop"
SCRIPT_SRC="$(dirname "$0")/memtop.py"

echo "🍎  memtop installer"
echo "────────────────────────────────"

# ── check memtop.py is next to this script ───────────────────────────────────
if [ ! -f "$SCRIPT_SRC" ]; then
  echo "✗  Could not find memtop.py next to this script."
  echo "   Make sure install.sh and memtop.py are in the same folder."
  exit 1
fi

# ── check / install psutil ───────────────────────────────────────────────────
echo "→  Checking for psutil..."
if ! python3 -c "import psutil" 2>/dev/null; then
  echo "→  Installing psutil..."
  pip3 install psutil --break-system-packages --quiet
  echo "✓  psutil installed"
else
  echo "✓  psutil already installed"
fi

# ── copy to /usr/local/bin ───────────────────────────────────────────────────
echo "→  Installing memtop to $INSTALL_DIR/$SCRIPT_NAME..."
sudo cp "$SCRIPT_SRC" "$INSTALL_DIR/$SCRIPT_NAME"
sudo chmod +x "$INSTALL_DIR/$SCRIPT_NAME"

echo ""
echo "✓  Done!  You can now run:"
echo ""
echo "     memtop              # snapshot"
echo "     memtop -w           # watch mode (refresh every 3s)"
echo "     memtop -w 5         # watch mode (refresh every 5s)"
echo "     memtop -f safari    # filter by app name"
echo "     memtop -n 20        # show top 20 apps"
echo "     memtop --help       # all options"
echo ""

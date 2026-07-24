#!/bin/bash

echo "Checking for Python installation..."

if ! command -v python3 &>/dev/null; then
    echo ""
    echo "[!] Python 3 was not found."

    if [[ "$OSTYPE" == "darwin"* ]]; then
        echo "Launching macOS Command Line Tools installer..."
        xcode-select --install
        echo "Please complete the installer prompt on your screen, then re-run this script."
    else
        echo "Please install Python 3 using your system package manager (e.g., sudo apt install python3 python3-pip)."
    fi
    exit 1
fi

echo "[✔] Python 3 detected!"

if [ -d ".venv" ]; then
    source .venv/bin/activate
elif [ -d "venv" ]; then
    source venv/bin/activate
fi

python3 -m pip install --upgrade pip
python3 -m pip install rich

echo ""
echo "Setup complete! You can now run main.py."
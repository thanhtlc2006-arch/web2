#!/bin/bash
# Script chạy Flask app + Ngrok cho Linux/Mac

echo "==================================="
echo "Flask App + Ngrok Launcher"
echo "==================================="

# Kiểm tra Python
if ! command -v python3 &> /dev/null; then
    echo "Error: Python 3 not installed!"
    exit 1
fi

# Cài đặt dependencies
echo "Installing dependencies..."
pip3 install -r requirements.txt

# Kiểm tra Ngrok
if ! command -v ngrok &> /dev/null; then
    echo "Warning: Ngrok not installed!"
    echo "Download from: https://ngrok.com/download"
    read -p "Press enter to continue..."
fi

# Chạy Flask
echo ""
echo "Starting Flask app on port 5000..."
echo ""
echo "After Flask starts, run this in another terminal:"
echo "  ngrok http 5000"
echo ""
python3 app.py

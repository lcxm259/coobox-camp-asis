#!/bin/bash
cd "$(dirname "$0")"

if [ ! -d ".venv" ]; then
  python3 -m venv .venv
fi

source .venv/bin/activate
python -m pip install -q -r requirements.txt
python -m playwright install chromium
python -m adc_video_download.main

echo
read -n 1 -s -r -p "运行结束，按任意键关闭窗口..."
echo

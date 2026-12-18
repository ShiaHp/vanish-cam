#!/bin/bash
# Starts the vanish demo. Loads the virtual camera driver if needed (asks for your password once per boot).
cd "$(dirname "$0")"
if ! grep -qx "Vanish Cam" /sys/class/video4linux/video*/name 2>/dev/null; then
  echo "Loading the virtual camera driver (v4l2loopback)..."
  sudo modprobe v4l2loopback video_nr=10 card_label="Vanish Cam" exclusive_caps=1 || echo "Could not load it; continuing with preview only."
fi
(sleep 1; xdg-open "http://127.0.0.1:8765/" >/dev/null 2>&1) &
exec python3 server.py

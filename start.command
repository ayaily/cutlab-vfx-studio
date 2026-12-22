#!/bin/bash
cd "$(dirname "$0")"
echo "Starting CUTLAB // AI Video VFX Studio on http://127.0.0.1:8765 ..."
(sleep 1.2 && open "http://127.0.0.1:8765") &
python3 server.py

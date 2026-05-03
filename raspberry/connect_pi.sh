#!/bin/bash

# ==========================================
# Raspberry Pi 5 Remote Connection Script
# via cpolar TCP tunnel
# ==========================================

DEFAULT_HOST="raspi-cpolar"

TARGET="${1:-$DEFAULT_HOST}"

echo "----------------------------------------"
echo "Connecting to Raspberry Pi 5..."
echo "Target: $TARGET"
echo "----------------------------------------"

ssh "$TARGET"

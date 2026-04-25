#!/bin/bash

# ==========================================
# Raspberry Pi 5 Remote Connection Script
# ==========================================

# Default Configuration
# You can change these values to match your specific setup
DEFAULT_USER="wq"
DEFAULT_HOST="100.69.235.13"

# Usage: ./connect_pi.sh [IP_ADDRESS_OR_HOSTNAME]
# If no argument is provided, it uses the default host.

TARGET_HOST="${1:-$DEFAULT_HOST}"
TARGET_USER="$DEFAULT_USER"

echo "----------------------------------------"
echo "Initializing connection to Raspberry Pi 5..."
echo "Target: $TARGET_USER@$TARGET_HOST"
echo "----------------------------------------"

# specific ssh key example: ssh -i ~/.ssh/id_rsa "$TARGET_USER@$TARGET_HOST"
ssh "$TARGET_USER@$TARGET_HOST"

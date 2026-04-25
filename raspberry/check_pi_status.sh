#!/bin/bash

# ==========================================
# Raspberry Pi 5 Status Check Script
# ==========================================

DEFAULT_USER="wq"
DEFAULT_HOST="100.69.235.13"

TARGET_HOST="${1:-$DEFAULT_HOST}"
TARGET_USER="$DEFAULT_USER"

echo "----------------------------------------"
echo "Fetching System Status from: $TARGET_USER@$TARGET_HOST"
echo "----------------------------------------"

# Execute commands remotely via SSH
ssh -T "$TARGET_USER@$TARGET_HOST" << 'ENDSSH'
    echo "=== CPU Model ==="
    lscpu | grep "Model name"
    
    echo ""
    echo "=== Temperature ==="
    vcgencmd measure_temp
    
    echo ""
    echo "=== Clock Speed (ARM) ==="
    vcgencmd measure_clock arm
    
    echo ""
    echo "=== Memory Usage ==="
    free -h
    
    echo ""
    echo "=== Disk Usage (Root) ==="
    df -h /
    
    echo ""
    echo "=== System Load ==="
    uptime
ENDSSH

echo "----------------------------------------"
echo "Status Check Complete."

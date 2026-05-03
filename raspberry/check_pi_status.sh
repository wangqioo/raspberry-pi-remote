#!/bin/bash

# ==========================================
# Raspberry Pi 5 Status Check Script
# via cpolar TCP tunnel
# ==========================================

DEFAULT_HOST="raspi-cpolar"

TARGET="${1:-$DEFAULT_HOST}"

echo "----------------------------------------"
echo "Fetching System Status from: $TARGET"
echo "----------------------------------------"

ssh -T "$TARGET" << 'ENDSSH'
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

    echo ""
    echo "=== cpolar Tunnel Status ==="
    systemctl is-active cpolar && echo "cpolar: running" || echo "cpolar: stopped"
ENDSSH

echo "----------------------------------------"
echo "Status Check Complete."

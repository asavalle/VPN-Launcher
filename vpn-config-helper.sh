#!/bin/bash
# Helper script for VPN launcher to manage config file operations
# This allows a single pkexec call instead of multiple prompts

ACTION="$1"
CONFIG_FILE="/etc/openfortivpn/config"

case "$ACTION" in
    read)
        if [ -f "$CONFIG_FILE" ]; then
            cat "$CONFIG_FILE"
        fi
        ;;
    write)
        # Read from stdin and write to config file
        cat > "$CONFIG_FILE"
        chmod 644 "$CONFIG_FILE"
        ;;
    *)
        echo "Usage: $0 {read|write}" >&2
        exit 1
        ;;
esac

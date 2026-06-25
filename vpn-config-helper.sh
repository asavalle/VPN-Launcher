#!/bin/bash
# Helper script for VPN launcher to manage config file operations.
#
# Modes:
#   read    one-shot: print the config file to stdout (kept for back-compat)
#   write   one-shot: read config from stdin and save it (kept for back-compat)
#   serve   long-lived: authenticate once (via pkexec) and then process
#           line-oriented commands on stdin, so the GUI can read/write the
#           config repeatedly for the rest of the session WITHOUT another
#           pkexec prompt.
#
# serve protocol (exactly one message per line, payloads are base64 so they
# never contain spaces or newlines):
#   GUI    -> helper:  READ
#   helper -> GUI:     OK <base64 file contents>   (empty payload if no file)
#   GUI    -> helper:  WRITE <base64 new contents>
#   helper -> GUI:     OK | ERR <message>
#   GUI    -> helper:  PING        ->  OK
#   GUI    -> helper:  QUIT        ->  (process exits)

ACTION="$1"
CONFIG_FILE="/etc/openfortivpn/config"

# Decode base64 from $1 and write it to the config file via a temp file.
write_config_from_b64() {
    local b64="$1"
    local tmp
    tmp=$(mktemp) || return 1
    if ! printf '%s' "$b64" | base64 -d > "$tmp" 2>/dev/null; then
        rm -f "$tmp"
        return 1
    fi
    mkdir -p "$(dirname "$CONFIG_FILE")" || { rm -f "$tmp"; return 1; }
    cp "$tmp" "$CONFIG_FILE" || { rm -f "$tmp"; return 1; }
    chmod 644 "$CONFIG_FILE"
    rm -f "$tmp"
    return 0
}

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
    serve)
        # Long-lived privileged session. One command per line on stdin.
        while IFS= read -r line; do
            cmd=${line%% *}
            arg=${line#* }
            # If there was no space, there is no argument.
            [ "$cmd" = "$line" ] && arg=""
            case "$cmd" in
                READ)
                    if [ -f "$CONFIG_FILE" ]; then
                        payload=$(base64 -w0 < "$CONFIG_FILE" 2>/dev/null)
                    else
                        payload=""
                    fi
                    printf 'OK %s\n' "$payload"
                    ;;
                WRITE)
                    if write_config_from_b64 "$arg"; then
                        printf 'OK\n'
                    else
                        printf 'ERR write failed\n'
                    fi
                    ;;
                PING)
                    printf 'OK\n'
                    ;;
                QUIT)
                    break
                    ;;
                *)
                    printf 'ERR unknown command\n'
                    ;;
            esac
        done
        ;;
    *)
        echo "Usage: $0 {read|write|serve}" >&2
        exit 1
        ;;
esac

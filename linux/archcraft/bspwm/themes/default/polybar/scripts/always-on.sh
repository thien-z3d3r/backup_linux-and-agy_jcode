#!/usr/bin/env bash
# Toggle Always On mode (keep screen awake by disabling X11 screen blanking,
# DPMS, and holding a systemd-inhibit idle/sleep lock).

export DISPLAY="${DISPLAY:-:0}"

RUNTIME_DIR="${XDG_RUNTIME_DIR:-/tmp}"
PID_FILE="$RUNTIME_DIR/polybar-always-on.pid"
SAVED_FILE="$RUNTIME_DIR/polybar-always-on.saved"

is_enabled() {
    local q
    q="$(xset q 2>/dev/null)" || return 1
    if printf '%s\n' "$q" | grep -q 'DPMS is Disabled' && \
       printf '%s\n' "$q" | grep -qE 'timeout:[[:space:]]+0[[:space:]]+cycle:'; then
        return 0
    fi
    return 1
}

save_current_timeouts() {
    local q ss_timeout ss_cycle dpms_standby dpms_suspend dpms_off
    q="$(xset q 2>/dev/null)" || return 0

    ss_timeout="$(printf '%s\n' "$q" | awk '/timeout:/ {print $2; exit}')"
    ss_cycle="$(printf '%s\n' "$q" | awk '/timeout:/ {print $4; exit}')"
    dpms_standby="$(printf '%s\n' "$q" | awk '/Standby:/ {print $2; exit}')"
    dpms_suspend="$(printf '%s\n' "$q" | awk '/Standby:/ {print $4; exit}')"
    dpms_off="$(printf '%s\n' "$q" | awk '/Standby:/ {print $6; exit}')"

    [[ "${ss_timeout:-0}" =~ ^[1-9][0-9]*$ ]] || ss_timeout=600
    [[ "${ss_cycle:-0}" =~ ^[1-9][0-9]*$ ]] || ss_cycle=600
    [[ "${dpms_standby:-0}" =~ ^[1-9][0-9]*$ ]] || dpms_standby=600
    [[ "${dpms_suspend:-0}" =~ ^[1-9][0-9]*$ ]] || dpms_suspend=600
    [[ "${dpms_off:-0}" =~ ^[1-9][0-9]*$ ]] || dpms_off=600

    printf '%s %s %s %s %s\n' \
        "$ss_timeout" "$ss_cycle" "$dpms_standby" "$dpms_suspend" "$dpms_off" > "$SAVED_FILE"
}

start_inhibit() {
    if [[ -f "$PID_FILE" ]]; then
        local existing_pid
        existing_pid="$(cat "$PID_FILE" 2>/dev/null)"
        if [[ -n "$existing_pid" ]] && kill -0 "$existing_pid" 2>/dev/null; then
            return 0
        fi
    fi

    if command -v systemd-inhibit >/dev/null 2>&1; then
        nohup systemd-inhibit \
            --what=idle:sleep \
            --who="polybar-always-on" \
            --why="Always On mode enabled" \
            --mode=block \
            sleep infinity </dev/null >/dev/null 2>&1 &
        printf '%s\n' "$!" > "$PID_FILE"
    fi
}

stop_inhibit() {
    if [[ -f "$PID_FILE" ]]; then
        local pid
        pid="$(cat "$PID_FILE" 2>/dev/null)"
        if [[ -n "$pid" ]] && kill -0 "$pid" 2>/dev/null; then
            kill "$pid" 2>/dev/null || true
        fi
        rm -f "$PID_FILE"
    fi
}

enable_always_on() {
    if ! is_enabled; then
        save_current_timeouts
    fi
    xset s off s noblank -dpms 2>/dev/null
    start_inhibit
    if command -v notify-send >/dev/null 2>&1; then
        notify-send -a "Polybar" -i preferences-desktop-screensaver \
            "Always On" "Enabled: screen sleep and blanking disabled"
    fi
}

disable_always_on() {
    local ss_timeout=600 ss_cycle=600 dpms_standby=600 dpms_suspend=600 dpms_off=600
    if [[ -f "$SAVED_FILE" ]]; then
        read -r ss_timeout ss_cycle dpms_standby dpms_suspend dpms_off < "$SAVED_FILE" || true
        rm -f "$SAVED_FILE"
    fi
    xset s "${ss_timeout:-600}" "${ss_cycle:-600}" s blank +dpms \
        dpms "${dpms_standby:-600}" "${dpms_suspend:-600}" "${dpms_off:-600}" 2>/dev/null
    stop_inhibit
    if command -v notify-send >/dev/null 2>&1; then
        notify-send -a "Polybar" -i preferences-desktop-screensaver \
            "Always On" "Disabled: normal screen sleep restored"
    fi
}

toggle_always_on() {
    if is_enabled; then
        disable_always_on
    else
        enable_always_on
    fi
}

print_status() {
    if is_enabled; then
        printf '%%{F#EBCB8B}%%{T2}\U000f0176%%{T-}%%{F-} On\n'
    else
        printf '%%{F#768bb2}%%{T2}\U000f0f8f%%{T-}%%{F-} %%{F#768bb2}Off%%{F-}\n'
    fi
}

case "${1:-status}" in
    status)
        print_status
        ;;
    toggle)
        toggle_always_on
        ;;
    on|enable)
        enable_always_on
        ;;
    off|disable)
        disable_always_on
        ;;
    *)
        echo "Usage: $0 {status|toggle|on|off}"
        exit 1
        ;;
esac

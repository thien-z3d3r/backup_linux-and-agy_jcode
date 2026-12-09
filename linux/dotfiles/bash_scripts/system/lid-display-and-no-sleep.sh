#!/bin/bash

set -u

export DISPLAY="${DISPLAY:-:0}"
export XAUTHORITY="${XAUTHORITY:-$HOME/.Xauthority}"

BSPMONITORS="$HOME/.config/bspwm/scripts/bspmonitors"

is_lid_closed() {
    local state
    state=$(busctl get-property org.freedesktop.UPower /org/freedesktop/UPower org.freedesktop.UPower LidIsClosed 2>/dev/null)
    if [[ "$state" == "b true" ]]; then
        return 0
    elif [[ "$state" == "b false" ]]; then
        return 1
    fi

    if grep -q "closed" /proc/acpi/button/lid/*/state 2>/dev/null; then
        return 0
    fi
    return 1
}

has_external_monitor() {
    xrandr -q 2>/dev/null | grep -E '^[^ ]+ connected' | grep -qvE '^(DP-0|eDP[^ ]*) '
}

handle_lid_state() {
    if is_lid_closed; then
        sleep 0.3
        is_lid_closed || return 0
        if has_external_monitor; then
            if [[ -x "$BSPMONITORS" ]]; then
                "$BSPMONITORS" --hotplug >/dev/null 2>&1 || true
            fi
            if xrandr -q 2>/dev/null | grep -qE '^DP-0 connected [0-9]+x[0-9]+'; then
                xrandr --output DP-0 --off >/dev/null 2>&1 || true
            fi
        else
            xset dpms force off >/dev/null 2>&1 || true
        fi
    else
        xset dpms force on >/dev/null 2>&1 || true
        if [[ -x "$BSPMONITORS" ]]; then
            "$BSPMONITORS" --hotplug >/dev/null 2>&1 || true
        fi
    fi
}

last_state=""
if is_lid_closed; then
    last_state="closed"
else
    last_state="open"
fi

stdbuf -oL gdbus monitor --system --dest org.freedesktop.UPower --object-path /org/freedesktop/UPower 2>/dev/null | \
while IFS= read -r line; do
    if [[ "$line" == *"LidIsClosed"* ]]; then
        if is_lid_closed; then
            current_state="closed"
        else
            current_state="open"
        fi

        if [[ "$current_state" != "$last_state" ]]; then
            last_state="$current_state"
            handle_lid_state
        fi
    fi
done

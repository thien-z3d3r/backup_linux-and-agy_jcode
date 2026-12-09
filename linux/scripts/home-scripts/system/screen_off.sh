#!/usr/bin/env bash
# ==============================================================================
# OLED Screen Off / Sleep (Burn-in Prevention)
# Works on Hyprland v0.57 Lua dispatcher and standard Wayland compositors
# ==============================================================================

# Ensure Hyprland instance signature is set
if [ -z "$HYPRLAND_INSTANCE_SIGNATURE" ]; then
    HYPRLAND_INSTANCE_SIGNATURE=$(ls -1t "${XDG_RUNTIME_DIR:-/run/user/$(id -u)}/hypr/" 2>/dev/null | head -n 1)
    export HYPRLAND_INSTANCE_SIGNATURE
fi

# Give user time to release keyboard/mouse so key-release doesn't wake screen
sleep 0.8

# Dispatch DPMS off using Hyprland v0.57 Lua dispatcher syntax
hyprctl dispatch "hl.dsp.dpms('off')" 2>/dev/null || hyprctl dispatch dpms off 2>/dev/null

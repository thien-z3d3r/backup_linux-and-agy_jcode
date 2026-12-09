#!/usr/bin/env bash
# ==============================================================================
# LENOVO BATTERY CHARGING MODE SELECTOR
# Manages:
#   - Long_Life: Conservation mode (locks at 80%, bypasses to AC power)
#   - Standard:  Normal charging (charges up to 100%)
#   - Fast:      Rapid / Super fast charging
# ==============================================================================

SYS_FILE="${SYS_FILE:-/sys/class/power_supply/BAT0/charge_types}"

get_current_mode() {
    if [ ! -r "$SYS_FILE" ]; then
        echo "unknown"
        return
    fi
    content=$(cat "$SYS_FILE")
    if [[ "$content" == *"[Long_Life]"* ]]; then
        echo "Long_Life"
    elif [[ "$content" == *"[Fast]"* ]]; then
        echo "Fast"
    elif [[ "$content" == *"[Standard]"* ]]; then
        echo "Standard"
    else
        echo "Standard"
    fi
}

set_mode() {
    local target="$1"
    python3 -c "
with open('$SYS_FILE', 'w') as f:
    f.write('$target\n')
" 2>/dev/null

    pkill -RTMIN+8 waybar 2>/dev/null

    case "$target" in
        "Long_Life")
            notify-send -i battery-charging-threshold "Lenovo Battery Mode" "Conservation Mode Active (Capped at 80%, using AC direct power)"
            ;;
        "Standard")
            notify-send -i battery-charging "Lenovo Battery Mode" "Normal Charging Active (Charges to 100%)"
            ;;
        "Fast")
            notify-send -i battery-caution "Lenovo Battery Mode" "Rapid Charge Active (Super fast charging enabled)"
            ;;
    esac
}

toggle_mode() {
    current=$(get_current_mode)
    case "$current" in
        "Long_Life")
            set_mode "Standard"
            ;;
        "Standard")
            set_mode "Fast"
            ;;
        "Fast")
            set_mode "Long_Life"
            ;;
        *)
            set_mode "Long_Life"
            ;;
    esac
}

menu_mode() {
    CHOICE=$(
        cat << 'EOF' |
⚡  Conservation Mode (Lock at 80% - AC direct power)
⚡  Normal Charging (Charge to 100%)
⚡  Rapid Charge (Super fast charging)
EOF
        if command -v rofi >/dev/null 2>&1; then
            rofi -dmenu -i -p "⚡ Charging Mode" -lines 3 -width 45 2>/dev/null
        elif command -v wofi >/dev/null 2>&1; then
            wofi --show dmenu -i --prompt "⚡ Charging Mode" --conf ~/.config/wofi/config -s ~/.config/wofi/style.css --normal-window 2>/dev/null
        else
            cat
        fi
    )

    case "$CHOICE" in
        *"Conservation"*)
            set_mode "Long_Life"
            ;;
        *"Normal"*)
            set_mode "Standard"
            ;;
        *"Rapid"*)
            set_mode "Fast"
            ;;
    esac
}

status_json() {
    mode=$(get_current_mode)
    case "$mode" in
        "Long_Life")
            echo '{"text": "⚡ 80%", "tooltip": "Lenovo Mode: Conservation (80% Cap)\nUses AC power directly to extend battery lifespan\n\n• Left-Click: Cycle mode\n• Right-Click: Select mode", "class": "conservation"}'
            ;;
        "Standard")
            echo '{"text": "⚡ 100%", "tooltip": "Lenovo Mode: Normal Charging (100%)\nCharges battery fully to 100%\n\n• Left-Click: Cycle mode\n• Right-Click: Select mode", "class": "standard"}'
            ;;
        "Fast")
            echo '{"text": "⚡ Rapid", "tooltip": "Lenovo Mode: Rapid Charging\nSuper fast charging enabled\n\n• Left-Click: Cycle mode\n• Right-Click: Select mode", "class": "rapid"}'
            ;;
        *)
            echo '{"text": "⚡ Mode", "tooltip": "Lenovo Charging Mode", "class": "unknown"}'
            ;;
    esac
}

case "$1" in
    "toggle")
        toggle_mode
        ;;
    "menu")
        menu_mode
        ;;
    "set")
        set_mode "$2"
        ;;
    "status")
        status_json
        ;;
    *)
        status_json
        ;;
esac

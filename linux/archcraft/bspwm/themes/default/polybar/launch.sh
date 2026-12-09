#!/usr/bin/env bash

## Copyright (C) 2020-2026 Aditya Shakya <adi1090x@gmail.com>

DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )"
if command -v light >/dev/null 2>&1; then
	CARD="$(light -L | grep 'backlight' | head -n1 | cut -d'/' -f3)"
else
	CARD="$(ls -1 /sys/class/backlight 2>/dev/null | head -n1)"
fi
INTERFACE="$(ip link | awk '/state UP/ {print $2}' | tr -d : | grep -Ev '^(lo|docker|br-|veth)' | head -n1)"
if command -v acpi >/dev/null 2>&1; then
	BAT="$(acpi -b)"
else
	BAT="$(ls -1 /sys/class/power_supply 2>/dev/null | grep '^BAT' | head -n1)"
fi
RFILE="$DIR/.module"

# Fix backlight and network modules
fix_modules() {
	if [[ -z "$CARD" ]]; then
		sed -i -e 's/backlight/bna/g' "$DIR"/config.ini
	elif [[ "$CARD" != *"intel_"* ]]; then
		sed -i -e 's/backlight/brightness/g' "$DIR"/config.ini
	fi

	if [[ -z "$BAT" ]]; then
		sed -i -e 's/battery/btna/g' "$DIR"/config.ini
	fi

	if [[ "$INTERFACE" == e* ]]; then
		sed -i -e 's/network/ethernet/g' "$DIR"/config.ini
	fi
}

# Launch the bar
launch_bar() {
	# Terminate already running bar instances
	killall -q polybar 2>/dev/null || true

	# Wait briefly for clean shutdown, then force-kill if hung on a disconnected output
	local i=0
	while pgrep -u "$UID" -x polybar >/dev/null 2>&1; do
		(( i++ >= 20 )) && { killall -9 -q polybar 2>/dev/null || true; break; }
		sleep 0.1
	done

	# Launch the bar on each active monitor
	local monitors
	monitors="$(polybar --list-monitors 2>/dev/null | cut -d":" -f1)"
	if [[ -z "$monitors" ]]; then
		monitors="$(xrandr -q 2>/dev/null | awk '/ connected/{print $1}')"
	fi
	for mon in $monitors; do
		MONITOR="$mon" polybar -q main -c "$DIR"/config.ini </dev/null >/dev/null 2>&1 &
	done
}

# Execute functions
if [[ ! -f "$RFILE" ]]; then
	fix_modules
	touch "$RFILE"
fi	
launch_bar

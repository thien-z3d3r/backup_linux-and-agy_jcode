#!/usr/bin/env bash

## Copyright (C) 2020-2026 Aditya Shakya <adi1090x@gmail.com>
##
## Apply wallpaper on bspwm startup

WALLPAPER='$HOME/.config/bspwm/themes/default/wallpaper'

if command -v hsetroot >/dev/null 2>&1; then
	hsetroot -cover "$WALLPAPER"
elif command -v feh >/dev/null 2>&1; then
	feh --bg-fill "$WALLPAPER"
fi

[ -r "$HOME/.profile" ] && emulate sh -c '. "$HOME/.profile"'

if [[ -z "${DISPLAY:-}" && -z "${WAYLAND_DISPLAY:-}" && "$(tty 2>/dev/null)" == "/dev/tty1" ]]; then
    exec startx > "/tmp/startx-$(date +%s).log" 2>&1
fi

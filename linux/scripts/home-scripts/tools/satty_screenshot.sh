#capturing partial screenshots with editing options

tempfile="/tmp/$(date +'%s.png')"
if grim -g "$(slurp)" "$tempfile"; then
    if command -v satty >/dev/null 2>&1; then
        satty -f "$tempfile" --init-tool brush --output-filename "$tempfile" --early-exit
    elif command -v swappy >/dev/null 2>&1; then
        swappy -f "$tempfile" -o "$tempfile"
    fi
    mkdir -p "$HOME/Pictures/Screenshots"
    mv "$tempfile" "$HOME/Pictures/Screenshots/"
    notify-send ".  Partial Screenshot Captured  ."
fi

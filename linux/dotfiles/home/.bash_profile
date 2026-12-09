if [ -r "$HOME/.profile" ]; then . "$HOME/.profile"; fi
case "$-" in *i*) if [ -r "$HOME/.bashrc" ]; then . "$HOME/.bashrc"; fi ;; esac
. "$HOME/.cargo/env"

# Added by jcode installer
export PATH="$HOME/.local/bin:$PATH"

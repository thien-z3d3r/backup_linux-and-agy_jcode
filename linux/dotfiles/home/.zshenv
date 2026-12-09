export ZDOTDIR="$HOME/.config/zsh"

for _p in "$HOME/.local/bin" "$HOME/.cargo/bin" "$HOME/.kilo/bin"; do
    case ":$PATH:" in
        *":$_p:"*) ;;
        *) [ -d "$_p" ] && PATH="$_p:$PATH" ;;
    esac
done
unset _p

[ -r "$ZDOTDIR/.zshenv" ] && . "$ZDOTDIR/.zshenv"

# Added by jcode installer
export PATH="$HOME/.local/bin:$PATH"

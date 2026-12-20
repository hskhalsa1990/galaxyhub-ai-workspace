#!/data/data/com.termux/files/usr/bin/bash

# GalaxyHub settings manager. Values are validated and written as KEY="value".
. "${GALAXYHUB_HOME:-$HOME/storage/shared/GalaxyHub}/core/safe.sh"

CONFIG_DIR="${GALAXYHUB_HOME:-$HOME/storage/shared/GalaxyHub}/config"
CONFIG_FILE="$CONFIG_DIR/galaxyhub.conf"

mkdir -p "$CONFIG_DIR"

write_defaults() {
cat > "$CONFIG_FILE" <<EOC
THEME="dark"
EDITOR="nano"
PYTHON="python"
GIT_USER=""
GIT_EMAIL=""
EOC
}

[ -f "$CONFIG_FILE" ] || write_defaults

# set_key KEY VALUE: rejects characters that would break the file, then rewrites the key.
set_key() {
    local key="$1" val="$2" tmp
    case "$val" in
        *\"*|*\$*|*\`*|*\\*|*[[:cntrl:]]*)
            echo "Value contains characters that are not allowed (\" \$ \` \\ or control characters)."
            sleep 2; return 1 ;;
    esac
    if [ "${#val}" -gt 100 ]; then echo "Value is too long (100 characters at most)."; sleep 2; return 1; fi
    tmp=$(mktemp) || return 1
    grep -v "^$key=" "$CONFIG_FILE" > "$tmp"
    printf '%s="%s"\n' "$key" "$val" >> "$tmp"
    mv "$tmp" "$CONFIG_FILE"
}

# Load values without executing the file: read each KEY="value" line.
load_value() {
    local key="$1"
    grep -E "^$key=" "$CONFIG_FILE" | head -1 | sed -E "s/^$key=\"?([^\"]*)\"?$/\1/"
}

while true
do
clear
echo "======================================"
echo "    GALAXYHUB SETTINGS MANAGER"
echo "======================================"
echo
echo "Current Settings"
echo "----------------"
echo "Theme      : $(load_value THEME)"
echo "Editor     : $(load_value EDITOR)"
echo "Python     : $(load_value PYTHON)"
echo "Git User   : $(load_value GIT_USER)"
echo "Git Email  : $(load_value GIT_EMAIL)"
echo
echo "1) Change Theme"
echo "2) Change Editor (used the next time you start GalaxyHub)"
echo "3) Set Python Command"
echo "4) Set Git Username"
echo "5) Set Git Email"
echo "6) View Config File"
echo "7) Reset Settings"
echo "8) Apply Git username and email to git"
echo "0) Exit"
echo

read -r -p "Choose: " ch || exit 0   # exit cleanly at end of input

case "$ch" in
1)
    read -r -p "Theme (dark/light/quiet-luxury/old-money): " t || exit 0
    # gh_set_theme also updates the Theme Manager's file, so both menus show the same theme.
    gh_set_theme "$t" || { echo "Theme must be dark, light, quiet-luxury or old-money."; sleep 2; }
    ;;
2)
    read -r -p "Editor (nano/vim/micro): " e || exit 0
    case "$e" in
        nano|vim|micro) set_key EDITOR "$e" ;;
        *) echo "Editor must be nano, vim or micro."; sleep 2 ;;
    esac
    ;;
3)
    read -r -p "Python command (e.g. python or python3): " p || exit 0
    case "$p" in
        ""|*[!a-zA-Z0-9._-]*) echo "Use letters, digits, dot, dash or underscore."; sleep 2 ;;
        *) set_key PYTHON "$p" ;;
    esac
    ;;
4)
    read -r -p "Git username: " u || exit 0
    set_key GIT_USER "$u"
    ;;
5)
    read -r -p "Git email: " em || exit 0
    set_key GIT_EMAIL "$em"
    ;;
6)
    clear
    cat "$CONFIG_FILE"
    echo
    read -r -p "Press Enter..." _ || exit 0
    ;;
7)
    read -r -p "Reset ALL settings to defaults? A copy is kept. (y/N): " yn || exit 0
    if [ "$yn" = y ] || [ "$yn" = Y ]; then
        cp -- "$CONFIG_FILE" "$CONFIG_FILE.$(date +%Y%m%d_%H%M%S).bak" 2>/dev/null
        write_defaults
        echo "Settings reset to defaults."
    else
        echo "Kept."
    fi
    sleep 1
    ;;
8)
    gu=$(load_value GIT_USER); ge=$(load_value GIT_EMAIL)
    if [ -z "$gu" ] || [ -z "$ge" ]; then
        echo "Set both a Git username (4) and a Git email (5) first."
    elif ! command -v git >/dev/null 2>&1; then
        echo "git is not installed. Run: pkg install git"
    else
        case "$ge" in *@?*.?*) ok=1 ;; *) ok=0 ;; esac
        if [ "$ok" != 1 ]; then echo "That does not look like an email address: $ge"
        else
            echo "This runs: git config --global user.name \"$gu\""
            echo "           git config --global user.email \"$ge\""
            read -r -p "Apply to your global git settings? (y/N): " yn || exit 0
            if [ "$yn" = y ] || [ "$yn" = Y ]; then
                if git config --global user.name "$gu" && git config --global user.email "$ge"; then
                    echo "Done."
                else
                    echo "git could not save the settings."
                fi
            else
                echo "Kept."
            fi
        fi
    fi
    read -r -p "Press Enter..." _ || exit 0
    ;;
0|q|Q)
    exit 0
    ;;
*)
    echo "Invalid Option"
    sleep 1
    ;;
esac

done

#!/data/data/com.termux/files/usr/bin/bash
# Input checks shared by GalaxyHub modules. Source this file: . "$BASE/core/safe.sh"

# gh_valid_name NAME: one file or folder name, never a path.
# Letters, digits, space, dot, dash, underscore; no leading dot; no "..", no "/"; max 80 characters.
gh_valid_name() {
    case "$1" in
        ""|.*|*/*|*..*|*[!A-Za-z0-9._\ -]*) return 1 ;;
    esac
    [ "${#1}" -le 80 ]
}

# gh_valid_url URL KIND: KIND is "web" (http, https, ftp) or "git" (also git://, ssh://, git@host:path).
# Rejects a leading dash (would be read as an option), whitespace and control characters.
gh_valid_url() {
    local url="$1" kind="${2:-web}"
    case "$url" in
        ""|-*|*[[:space:]]*|*[[:cntrl:]]*) return 1 ;;
    esac
    case "$kind" in
        web) case "$url" in http://?*|https://?*|ftp://?*) return 0 ;; esac ;;
        git) case "$url" in http://?*|https://?*|git://?*|ssh://?*|git@?*:?*) return 0 ;; esac ;;
    esac
    return 1
}

# gh_bad MESSAGE: tell the user and pause briefly.
gh_bad() { echo "$1"; sleep 2; }

# gh_backup BASE BACKUP_DIR FILE: write a .tar.gz of the BASE folder to FILE.
# If BACKUP_DIR is inside BASE it is left out, so a backup never contains older backups.
# On failure the partial file is removed and the return value is non-zero.
gh_backup() {
    local base="$1" dir="$2" file="$3" excl=()
    case "$dir/" in
        "$base"/*) excl=(--exclude="$(basename "$base")${dir#"$base"}") ;;
    esac
    if tar -czf "$file" "${excl[@]}" -C "$(dirname "$base")" "$(basename "$base")"; then
        return 0
    fi
    rm -f -- "$file"
    return 1
}

# gh_conf_value FILE KEY: print the value of KEY="value" (quotes optional) without running the file.
gh_conf_value() {
    grep -E "^$2=" "$1" 2>/dev/null | head -1 | sed -E "s/^$2=\"?([^\"]*)\"?$/\1/"
}

# gh_set_theme THEME: one place that sets the theme. Writes config/theme.conf (Theme Manager) and, if
# config/galaxyhub.conf exists, its THEME line too (Settings), so the two never disagree.
# THEME must be dark, light, quiet-luxury or old-money; returns non-zero otherwise.
gh_set_theme() {
    local dir="${GALAXYHUB_HOME:-$HOME/storage/shared/GalaxyHub}/config" tmp
    case "$1" in dark|light|quiet-luxury|old-money) ;; *) return 1 ;; esac
    mkdir -p "$dir" || return 1
    echo "THEME=$1" > "$dir/theme.conf" || return 1
    if [ -f "$dir/galaxyhub.conf" ]; then
        tmp=$(mktemp) || return 1
        grep -v "^THEME=" "$dir/galaxyhub.conf" > "$tmp"
        printf 'THEME="%s"\n' "$1" >> "$tmp"
        mv -- "$tmp" "$dir/galaxyhub.conf" || { rm -f "$tmp"; return 1; }
    fi
    return 0
}

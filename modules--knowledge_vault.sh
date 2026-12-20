#!/data/data/com.termux/files/usr/bin/bash

# Knowledge Vault: save notes and links as plain Markdown files, searchable offline.
BASE="${GALAXYHUB_HOME:-$HOME/storage/shared/GalaxyHub}"
VAULT="$BASE/data/vault"
mkdir -p "$VAULT"

slugify() { echo "$1" | tr -cd 'a-zA-Z0-9 _-' | tr ' ' '-' | cut -c1-60; }

save_note() {
    local title body line file
    read -r -p "Title: " title || return
    [ -z "$title" ] && { echo "Title is required."; sleep 1; return; }
    echo "Note (finish with a line containing only a dot):"
    body=""
    while IFS= read -r line || break; do
        [ "$line" = "." ] && break
        body+="$line"$'\n'
    done
    file="$VAULT/$(date +%Y%m%d-%H%M%S)-$(slugify "$title").md"
    printf '# %s\nDate: %s\n\n%s' "$title" "$(date +%Y-%m-%d)" "$body" > "$file"
    echo "Saved: $(basename "$file")"; sleep 1
}

save_link() {
    local title url file
    read -r -p "Title: " title || return
    read -r -p "URL (http, https or file): " url || return
    case "$url" in
        http://*|https://*|file://*) ;;
        *) echo "URL must start with http://, https:// or file://."; sleep 2; return ;;
    esac
    file="$VAULT/$(date +%Y%m%d-%H%M%S)-$(slugify "$title").md"
    printf '# %s\nDate: %s\nLink: %s\n' "$title" "$(date +%Y-%m-%d)" "$url" > "$file"
    echo "Saved link."; sleep 1
}

# Newest first, same order used everywhere so numbers match.
list_notes() { ls -1t "$VAULT"/*.md 2>/dev/null; }

show_list() {
    local i=0 f
    while IFS= read -r f; do i=$((i+1)); echo "$i) $(head -1 "$f" | sed 's/^# //')"; done < <(list_notes)
    [ $i -eq 0 ] && echo "The vault is empty."
}

search_notes() {
    local q hits f
    read -r -p "Search for: " q || return
    [ -z "$q" ] && return
    hits=$(grep -rilF -- "$q" "$VAULT" 2>/dev/null | sort)
    if [ -z "$hits" ]; then echo "No matches."; else
        while IFS= read -r f; do echo "- $(head -1 "$f" | sed 's/^# //')  [$(basename "$f")]"; done <<< "$hits"
    fi
}

view_note() {
    local n f
    read -r -p "Number: " n || return
    f=$(list_notes | sed -n "${n}p" 2>/dev/null)
    if [[ "$n" =~ ^[0-9]+$ ]] && [ -n "$f" ]; then cat "$f"; else echo "No such note."; fi
    echo; read -r -p "Press Enter..." _ || true
}

while true
do
clear
echo "======================================"
echo "          KNOWLEDGE VAULT"
echo "======================================"
echo
echo "1) Save note"
echo "2) Save link"
echo "3) List notes"
echo "4) Search"
echo "5) View note"
echo "0) Exit"
echo
read -r -p "Choose: " c || exit 0
case "$c" in
1) save_note ;;
2) save_link ;;
3) clear; show_list; echo; read -r -p "Press Enter..." _ || exit 0 ;;
4) search_notes; echo; read -r -p "Press Enter..." _ || exit 0 ;;
5) view_note ;;
0) exit 0 ;;
*) echo "Invalid Option"; sleep 1 ;;
esac
done

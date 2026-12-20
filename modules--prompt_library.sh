#!/data/data/com.termux/files/usr/bin/bash

# Prompt Library: prompts are Markdown files in data/prompts/.
BASE="${GALAXYHUB_HOME:-$HOME/storage/shared/GalaxyHub}"
DIR="$BASE/data/prompts"
BACKUP="$BASE/backup"
mkdir -p "$DIR" "$BACKUP"

# valid_name NAME: letters, digits, space, dot, dash, underscore; no leading dot; no path parts.
valid_name() {
    case "$1" in
        ""|.*|*/*|*..*|*[!A-Za-z0-9._\ -]*) return 1 ;;
    esac
    [ "${#1}" -le 80 ]
}

# resolve NAME: accepts "name" or "name.md" and prints the file name that exists (or name.md).
resolve() {
    local n="${1%.md}"
    valid_name "$n" || return 1
    echo "$n.md"
}

list_prompts() { ls -1 "$DIR" 2>/dev/null | grep '\.md$' | sed 's/\.md$//'; }

pause() { read -r -p "Press Enter..." _ || exit 0; }

while true
do
clear
echo "======================================"
echo "      GALAXYHUB PROMPT LIBRARY"
echo "======================================"
echo
echo "1) New Prompt"
echo "2) View Prompts"
echo "3) Search Prompt"
echo "4) Delete Prompt"
echo "5) Export Prompts"
echo "0) Exit"
echo

read -r -p "Choice: " c || exit 0

case "$c" in

1)
    read -r -p "Prompt Name: " n || exit 0
    if ! f=$(resolve "$n"); then
        echo "Invalid name. Use letters, digits, space, . - _ (max 80)."; sleep 2
    elif [ -e "$DIR/$f" ]; then
        echo "'$n' already exists. Delete it first or choose another name."; sleep 2
    else
        echo
        echo "Write Prompt (CTRL+D to Save)"
        cat > "$DIR/$f"
    fi
    ;;

2)
    list_prompts
    echo
    read -r -p "Open (name): " n || exit 0
    if f=$(resolve "$n") && [ -f "$DIR/$f" ]; then less "$DIR/$f"; else echo "No such prompt."; sleep 1; fi
    ;;

3)
    read -r -p "Keyword: " k || exit 0
    if [ -n "$k" ]; then
        grep -rniF -e "$k" -- "$DIR" | sed "s#^$DIR/##" || echo "No matches."
    fi
    pause
    ;;

4)
    list_prompts
    read -r -p "Delete (name): " n || exit 0
    if f=$(resolve "$n") && [ -f "$DIR/$f" ]; then
        read -r -p "Delete '$n'? (y/N): " yn || exit 0
        if [ "$yn" = y ] || [ "$yn" = Y ]; then rm -f -- "$DIR/$f"; echo "Deleted."; else echo "Kept."; fi
    else
        echo "No such prompt."
    fi
    pause
    ;;

5)
    out="$BACKUP/prompts_$(date +%Y%m%d_%H%M%S).tar.gz"
    if tar -czf "$out" -C "$BASE/data" prompts; then echo "Exported to: $out"; else echo "Export failed."; fi
    pause
    ;;

0)
    exit 0
    ;;

*)
    echo "Invalid"
    sleep 1
    ;;

esac

done

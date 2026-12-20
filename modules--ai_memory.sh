#!/data/data/com.termux/files/usr/bin/bash

# AI Memory: short notes the AI hub can refer back to.
# Notes are stored in notes.txt. ai_context.md is regenerated after every change so the hub can read it.
BASE="${GALAXYHUB_HOME:-$HOME/storage/shared/GalaxyHub}"
MEM="$BASE/data/memory"
NOTES="$MEM/notes.txt"
CONTEXT="$MEM/ai_context.md"
mkdir -p "$MEM"; touch "$NOTES"

write_context() {
    {
        echo "# GalaxyHub AI memory"
        echo
        echo "Notes the user asked to keep. Refer to them when relevant."
        echo
        while IFS='|' read -r ts text; do
            echo "- [$ts] $text"
        done < "$NOTES"
    } > "$CONTEXT"
}

add_note() {
    local text
    read -r -p "Note: " text || return
    # Same cleaning as the backend: control characters (including ESC) and '|' (the field
    # separator) become spaces, runs of spaces collapse, and the note is 1 to 500 characters.
    text=$(printf '%s' "$text" | tr '[:cntrl:]|' '  ' | tr -s ' ' | sed 's/^ //; s/ $//')
    [ -z "$text" ] && return
    if [ "${#text}" -gt 500 ]; then echo "Note is too long (${#text} characters; the limit is 500)."; sleep 2; return; fi
    echo "$(date +%Y-%m-%d_%H:%M)|$text" >> "$NOTES"
    write_context; echo "Saved."; sleep 1
}

list_notes() {
    local i=0 ts text
    while IFS='|' read -r ts text; do i=$((i+1)); echo "$i) [$ts] $text"; done < "$NOTES"
    [ $i -eq 0 ] && echo "No notes yet."
}

search_notes() {
    local q
    read -r -p "Search for: " q || return
    [ -z "$q" ] && return
    local hits
    hits=$(grep -niF -- "$q" "$NOTES")
    if [ -n "$hits" ]; then printf '%s\n' "$hits" | sed 's/|/  /'; else echo "No matches."; fi
}

forget_note() {
    local n tmp
    list_notes; read -r -p "Number to forget (0 to cancel): " n || return
    if [ "$n" = 0 ]; then return; fi
    if ! [[ "$n" =~ ^[0-9]+$ ]] || [ "$n" -lt 1 ] || [ "$n" -gt "$(wc -l < "$NOTES")" ]; then
        echo "No such note."; sleep 1; return
    fi
    tmp=$(mktemp) || return
    if sed "${n}d" "$NOTES" > "$tmp" && mv "$tmp" "$NOTES"; then :; else rm -f "$tmp"; echo "Could not update the notes."; sleep 2; return; fi
    write_context; echo "Forgotten."; sleep 1
}

write_context
while true
do
clear
echo "======================================"
echo "            AI MEMORY"
echo "======================================"
echo
echo "1) Add note"
echo "2) List notes"
echo "3) Search"
echo "4) Forget a note"
echo "0) Exit"
echo
read -r -p "Choose: " c || exit 0
case "$c" in
1) add_note ;;
2) clear; list_notes; echo; read -r -p "Press Enter..." _ || exit 0 ;;
3) search_notes; echo; read -r -p "Press Enter..." _ || exit 0 ;;
4) forget_note ;;
0) exit 0 ;;
*) echo "Invalid Option"; sleep 1 ;;
esac
done

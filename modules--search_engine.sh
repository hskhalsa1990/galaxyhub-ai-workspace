#!/data/data/com.termux/files/usr/bin/bash

BASE="${GALAXYHUB_HOME:-$HOME/storage/shared/GalaxyHub}"

# show_hits COMMAND...: run a search, drop control characters (a matched line could hold ESC codes),
# show at most 200 lines, and say so when nothing matched.
show_hits() {
    local out
    out=$("$@" 2>/dev/null | head -200 | LC_ALL=C tr -d '\000-\010\013-\037\177')
    if [ -n "$out" ]; then printf '%s\n' "$out"; else echo "No matches."; fi
}

# search_names TEXT [PATTERN]: files whose path under GalaxyHub contains TEXT (plain text, no
# wildcards), optionally only names matching PATTERN such as '*.sh'. repos, .git, venv skipped.
search_names() {
    local text="$1" pat="${2:-*}" out
    out=$(find "$BASE" \( -path "$BASE/repos" -o -name .git -o -name venv -o -name node_modules \) -prune \
        -o -type f -name "$pat" -printf '%P\n' 2>/dev/null | grep -iF -- "$text" | head -200 \
        | LC_ALL=C tr -d '\000-\010\013-\037\177')
    if [ -n "$out" ]; then printf '%s\n' "$out"; else echo "No matches."; fi
}

while true
do
clear
echo "===================================="
echo "      GALAXYHUB SEARCH ENGINE"
echo "===================================="
echo
echo "1) Search Files"
echo "2) Search Text"
echo "3) Search Scripts"
echo "4) Search Markdown"
echo "0) Exit"
echo

read -r -p "Choice: " c || exit 0

case "$c" in

1)
read -r -p "Filename: " k || exit 0
[ -n "$k" ] && search_names "$k"
read -r -p "Press Enter..." _ || exit 0
;;

2)
read -r -p "Keyword: " k || exit 0
[ -n "$k" ] && show_hits grep -rniIF --exclude-dir=repos --exclude-dir=.git --exclude-dir=venv --exclude-dir=node_modules -e "$k" -- "$BASE"
read -r -p "Press Enter..." _ || exit 0
;;

3)
read -r -p "Script Name: " k || exit 0
[ -n "$k" ] && search_names "$k" '*.sh'
read -r -p "Press Enter..." _ || exit 0
;;

4)
read -r -p "Markdown Keyword: " k || exit 0
[ -n "$k" ] && show_hits grep -rniIF --include='*.md' --exclude-dir=repos --exclude-dir=.git --exclude-dir=venv --exclude-dir=node_modules -e "$k" -- "$BASE"
read -r -p "Press Enter..." _ || exit 0
;;

0|q|Q)
exit 0
;;

*)
echo "Invalid Choice"
sleep 1
;;

esac
done

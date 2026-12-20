#!/data/data/com.termux/files/usr/bin/bash

# Legacy prompts folder (prompts/library). The newer Prompt Library is modules/prompt_library.sh.
BASE="${GALAXYHUB_HOME:-$HOME/storage/shared/GalaxyHub}"
. "$BASE/core/safe.sh"

PROMPTS="$BASE/prompts/library"
mkdir -p "$PROMPTS"

# prompt_file NAME: print the path of an existing prompt; accepts "name" or "name.txt".
prompt_file() {
    local n="${1%.txt}"
    gh_valid_name "$n" && [ -f "$PROMPTS/$n.txt" ] && printf '%s\n' "$PROMPTS/$n.txt"
}

pause() { read -r -p "Press Enter..." _ || exit 0; }

while true
do
clear
echo "======================================="
echo "      GALAXYHUB PROMPT LIBRARY"
echo "======================================="
echo
echo "1) Add Prompt"
echo "2) View Prompts"
echo "3) Read Prompt"
echo "4) Delete Prompt"
echo "5) Search Prompt"
echo "0) Exit"
echo
read -r -p "Choose: " ch || exit 0

case "$ch" in

1)
read -r -p "Prompt Name: " name || exit 0
if ! gh_valid_name "$name"; then echo "Invalid name (no folders, no leading dot)."
elif [ -e "$PROMPTS/$name.txt" ]; then echo "A prompt called '$name' already exists."
else
  echo
  echo "Enter your prompt."
  echo "Press Ctrl+D when finished."
  cat > "$PROMPTS/$name.txt"
  echo
  echo "Saved."
fi
pause
;;

2)
echo
ls "$PROMPTS"
echo
pause
;;

3)
echo
ls "$PROMPTS"
echo
read -r -p "Prompt filename: " file || exit 0
if f=$(prompt_file "$file"); then clear; cat -- "$f"; else echo "No such prompt."; fi
echo
pause
;;

4)
echo
ls "$PROMPTS"
echo
read -r -p "Delete filename: " file || exit 0
if f=$(prompt_file "$file"); then
  read -r -p "Delete '$(basename "$f")'? (y/N): " yn || exit 0
  if [ "$yn" = y ] || [ "$yn" = Y ]; then rm -f -- "$f"; echo "Deleted."; else echo "Kept."; fi
else echo "No such prompt."; fi
pause
;;

5)
read -r -p "Keyword: " key || exit 0
[ -n "$key" ] && find "$PROMPTS" -mindepth 1 -printf '%P\n' | grep -iF -- "$key" | head -200
pause
;;

0|q|Q)
exit 0
;;

*)
echo "Invalid option."
sleep 1
;;

esac
done

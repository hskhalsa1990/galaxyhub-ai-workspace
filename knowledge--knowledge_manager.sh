#!/data/data/com.termux/files/usr/bin/bash

# Legacy notes folder (knowledge/notes). The newer Knowledge Vault is modules/knowledge_vault.sh.
BASE="${GALAXYHUB_HOME:-$HOME/storage/shared/GalaxyHub}"
. "$BASE/core/safe.sh"

VAULT="$BASE/knowledge/notes"
mkdir -p "$VAULT"

# note_file NAME: print the path of an existing note; accepts "name" or "name.md".
note_file() {
    local n="${1%.md}"
    gh_valid_name "$n" && [ -f "$VAULT/$n.md" ] && printf '%s\n' "$VAULT/$n.md"
}

pause() { read -r -p "Press Enter..." _ || exit 0; }

while true
do
clear
echo "======================================"
echo "      GALAXYHUB KNOWLEDGE VAULT"
echo "======================================"
echo
echo "1) New Note"
echo "2) List Notes"
echo "3) Read Note"
echo "4) Edit Note"
echo "5) Delete Note"
echo "6) Search Notes"
echo "0) Exit"
echo
read -r -p "Choose: " ch || exit 0

case "$ch" in

1)
read -r -p "Note Name: " name || exit 0
if ! gh_valid_name "$name"; then echo "Invalid name (no folders, no leading dot)."
elif [ -e "$VAULT/$name.md" ]; then echo "A note called '$name' already exists."
else
  { echo "# $name"; echo ""; } > "$VAULT/$name.md"
  echo "Write your note below."
  echo "Press Ctrl+D when finished."
  cat >> "$VAULT/$name.md"
  echo
  echo "Saved."
fi
pause
;;

2)
echo
ls "$VAULT"
echo
pause
;;

3)
echo
ls "$VAULT"
echo
read -r -p "Filename: " file || exit 0
if f=$(note_file "$file"); then clear; cat -- "$f"; else echo "No such note."; fi
echo
pause
;;

4)
echo
ls "$VAULT"
echo
read -r -p "Filename: " file || exit 0
if f=$(note_file "$file"); then ${EDITOR:-nano} "$f"; else echo "No such note."; pause; fi
;;

5)
echo
ls "$VAULT"
echo
read -r -p "Delete filename: " file || exit 0
if f=$(note_file "$file"); then
  read -r -p "Delete '$(basename "$f")'? (y/N): " yn || exit 0
  if [ "$yn" = y ] || [ "$yn" = Y ]; then rm -f -- "$f"; echo "Deleted."; else echo "Kept."; fi
else echo "No such note."; fi
pause
;;

6)
read -r -p "Search keyword: " key || exit 0
[ -n "$key" ] && grep -RinF -- "$key" "$VAULT" | head -200
pause
;;

0|q|Q)
exit 0
;;

*)
echo "Invalid option"
sleep 1
;;

esac
done

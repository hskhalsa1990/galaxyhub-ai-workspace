#!/data/data/com.termux/files/usr/bin/bash

BASE="${GALAXYHUB_HOME:-$HOME/storage/shared/GalaxyHub}"

# expand_tilde PATH: a typed "~" or "~/x" means your home folder (read does not expand it).
expand_tilde() {
    case "$1" in
        "~") printf '%s\n' "$HOME" ;;
        "~/"*) printf '%s\n' "$HOME/${1#"~/"}" ;;
        *) printf '%s\n' "$1" ;;
    esac
}

# target_of SRC DST: the path that cp or mv would actually write (DST/name when DST is a folder).
target_of() {
    if [ -d "$2" ]; then printf '%s\n' "${2%/}/$(basename -- "$1")"; else printf '%s\n' "$2"; fi
}

# overwrite_ok TARGET: true if TARGET does not exist or the user agrees to replace it.
overwrite_ok() {
    [ -e "$1" ] || [ -L "$1" ] || return 0
    local yn
    read -r -p "'$1' already exists. Replace it? (y/N): " yn || exit 0
    [ "$yn" = y ] || [ "$yn" = Y ]
}

while true
do
clear
echo "========================================="
echo "      GALAXYHUB FILE MANAGER"
echo "========================================="
echo
echo "Current Folder:"
pwd
echo
echo "1) List Files"
echo "2) Change Directory"
echo "3) Create Folder"
echo "4) Create File"
echo "5) View File"
echo "6) Edit File"
echo "7) Copy File"
echo "8) Move File"
echo "9) Delete File/Folder"
echo "10) Search"
echo "11) Disk Usage"
echo "0) Exit"
echo
read -r -p "Choose: " ch || exit 0

case "$ch" in

1)
ls -lah
read -r -p "Press Enter..." _ || exit 0
;;

2)
read -r -p "Directory: " dir || exit 0
dir=$(expand_tilde "$dir")
cd -- "$dir" 2>/dev/null || echo "Folder not found."
read -r -p "Press Enter..." _ || exit 0
;;

3)
read -r -p "Folder Name: " dir || exit 0
if mkdir -p -- "$dir"; then echo "Created."; else echo "Could not create the folder."; fi
read -r -p "Press Enter..." _ || exit 0
;;

4)
read -r -p "File Name: " file || exit 0
if [ -e "$file" ]; then echo "'$file' already exists."
elif touch -- "$file"; then echo "Created."; else echo "Could not create the file."; fi
read -r -p "Press Enter..." _ || exit 0
;;

5)
read -r -p "File Name: " file || exit 0
clear
if [ -f "$file" ]; then
  # Show at most 1 MB and drop control characters (such as ESC) so a file cannot drive the terminal.
  head -c 1048576 -- "$file" | LC_ALL=C tr -d '\000-\010\013-\037\177'
  [ "$(wc -c < "$file")" -gt 1048576 ] && echo "... (only the first 1 MB is shown)"
else echo "Not a file."; fi
echo
read -r -p "Press Enter..." _ || exit 0
;;

6)
read -r -p "File Name: " file || exit 0
${EDITOR:-nano} -- "$file"
;;

7)
read -r -p "Source: " src || exit 0
read -r -p "Destination: " dst || exit 0
if [ ! -e "$src" ]; then echo "Source not found."
elif overwrite_ok "$(target_of "$src" "$dst")"; then
  if cp -r -- "$src" "$dst"; then echo "Copied."; else echo "Copy failed."; fi
else echo "Kept the existing file."; fi
read -r -p "Press Enter..." _ || exit 0
;;

8)
read -r -p "Source: " src || exit 0
read -r -p "Destination: " dst || exit 0
if [ ! -e "$src" ] && [ ! -L "$src" ]; then echo "Source not found."
elif overwrite_ok "$(target_of "$src" "$dst")"; then
  if mv -- "$src" "$dst"; then echo "Moved."; else echo "Move failed."; fi
else echo "Kept the existing file."; fi
read -r -p "Press Enter..." _ || exit 0
;;

9)
read -r -p "Delete: " item || exit 0
case "$item" in
    ""|"/"|"."|".."|"~"|"$HOME"|"$HOME/"|"$HOME/storage"|"$HOME/storage/shared"|*"/.."|*"/../"*)
        echo "Refusing to delete '$item'." ;;
    *)
        if [ ! -e "$item" ] && [ ! -L "$item" ]; then echo "No such file or folder."
        else
            read -r -p "Really delete '$item' and everything inside it? (y/N): " yn || exit 0
            if [ "$yn" = y ] || [ "$yn" = Y ]; then rm -rf -- "$item"; echo "Deleted."; else echo "Kept."; fi
        fi ;;
esac
read -r -p "Press Enter..." _ || exit 0
;;

10)
read -r -p "Keyword: " key || exit 0
# plain-text match on the path below this folder (no wildcards), at most 200 results
find . -mindepth 1 -printf '%P\n' 2>/dev/null | grep -iF -- "$key" | head -200
read -r -p "Press Enter..." _ || exit 0
;;

11)
du -sh .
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

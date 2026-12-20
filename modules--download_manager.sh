#!/data/data/com.termux/files/usr/bin/bash

. "${GALAXYHUB_HOME:-$HOME/storage/shared/GalaxyHub}/core/safe.sh"

DOWNLOADS="${GALAXYHUB_HOME:-$HOME/storage/shared/GalaxyHub}/downloads"

mkdir -p "$DOWNLOADS"

# need_cmd NAME [PACKAGE]: tell the user how to install a missing tool instead of "command not found".
need_cmd() {
    command -v "$1" >/dev/null 2>&1 && return 0
    echo "$1 is not installed. Run: pkg install ${2:-$1}"
    return 1
}

while true
do
clear
echo "======================================="
echo "     GALAXYHUB DOWNLOAD MANAGER"
echo "======================================="
echo
echo "1) Download File (wget)"
echo "2) Download File (curl)"
echo "3) Clone GitHub Repository"
echo "4) List Downloads"
echo "5) Delete Download"
echo "6) Show Disk Usage"
echo "0) Exit"
echo
read -r -p "Choose: " ch || exit 0

case "$ch" in

1)
read -r -p "File URL: " url || exit 0
if gh_valid_url "$url" web; then need_cmd wget && ( cd "$DOWNLOADS" && wget -- "$url" ); else echo "URL must start with http://, https:// or ftp:// and have no spaces."; fi
read -r -p "Press Enter..." _ || exit 0
;;

2)
read -r -p "File URL: " url || exit 0
read -r -p "Save As: " name || exit 0
if ! gh_valid_url "$url" web; then echo "URL must start with http://, https:// or ftp:// and have no spaces."
elif ! gh_valid_name "$name"; then echo "Invalid file name (no folders, no leading dot)."
elif [ -e "$DOWNLOADS/$name" ]; then echo "'$name' already exists. Delete it first or pick another name."
else need_cmd curl && ( cd "$DOWNLOADS" && curl -fL -o "$name.part" -- "$url" && mv -f -- "$name.part" "$name" && echo "Saved $name" || { rm -f -- "$name.part"; echo "Download failed."; } ); fi
read -r -p "Press Enter..." _ || exit 0
;;

3)
read -r -p "GitHub Repository URL: " repo || exit 0
if gh_valid_url "$repo" git; then need_cmd git && ( cd "$DOWNLOADS" && git -c protocol.ext.allow=never clone -- "$repo" ); else echo "Not a valid git URL (https://, git://, ssh:// or git@host:path)."; fi
read -r -p "Press Enter..." _ || exit 0
;;

4)
clear
ls -lh "$DOWNLOADS"
echo
read -r -p "Press Enter..." _ || exit 0
;;

5)
ls "$DOWNLOADS"
echo
read -r -p "Filename: " file || exit 0
if gh_valid_name "$file" && [ -e "$DOWNLOADS/$file" ]; then
  read -r -p "Delete '$file'? (y/N): " yn || exit 0
  if [ "$yn" = y ] || [ "$yn" = Y ]; then rm -rf -- "$DOWNLOADS/$file"; echo "Deleted."; else echo "Kept."; fi
else echo "No such file."; fi
read -r -p "Press Enter..." _ || exit 0
;;

6)
du -sh "$DOWNLOADS"
echo
read -r -p "Press Enter..." _ || exit 0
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

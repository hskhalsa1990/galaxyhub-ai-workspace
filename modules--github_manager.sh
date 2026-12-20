#!/data/data/com.termux/files/usr/bin/bash

. "${GALAXYHUB_HOME:-$HOME/storage/shared/GalaxyHub}/core/safe.sh"

REPOS="${GALAXYHUB_HOME:-$HOME/storage/shared/GalaxyHub}/repos"

while true; do
clear
echo "===================================="
echo "      GALAXYHUB GITHUB MANAGER"
echo "===================================="
echo
echo "1) Clone Repository"
echo "2) List Repositories"
echo "3) Update All"
echo "4) Git Status"
echo "5) Search Repository"
echo "0) Exit"
echo
read -r -p "Select: " ch || exit 0

case $ch in

1)
read -r -p "GitHub URL: " url || exit 0
if gh_valid_url "$url" git; then ( cd "$REPOS" && git clone -- "$url" ); else echo "Not a valid git URL (https://, git://, ssh:// or git@host:path)."; fi
read -r -p "Press Enter..." _ || exit 0
;;

2)
ls "$REPOS"
read -r -p "Press Enter..." _ || exit 0
;;

3)
for d in "$REPOS"/*; do
if [ -d "$d/.git" ]; then
echo "Updating $(basename "$d")..."
cd "$d"
git pull
fi
done
read -r -p "Done. Press Enter..." || exit 0
;;

4)
for d in "$REPOS"/*; do
if [ -d "$d/.git" ]; then
echo
echo "===== $(basename "$d") ====="
cd "$d"
git status --short
fi
done
read -r -p "Press Enter..." _ || exit 0
;;

5)
read -r -p "Keyword: " key || exit 0
find "$REPOS" -iname "*$key*"
read -r -p "Press Enter..." _ || exit 0
;;

0)
exit
;;

*)
echo "Invalid Option"
sleep 1
;;

esac
done

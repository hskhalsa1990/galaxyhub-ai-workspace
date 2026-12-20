#!/data/data/com.termux/files/usr/bin/bash

. "${GALAXYHUB_HOME:-$HOME/storage/shared/GalaxyHub}/core/safe.sh"

BASE="${GALAXYHUB_HOME:-$HOME/storage/shared/GalaxyHub}"
BACKUP="${GALAXYHUB_BACKUPS:-$HOME/storage/shared/GalaxyHub_Backups}"

mkdir -p "$BACKUP"

while true
do
clear

echo "========================================="
echo "      GALAXYHUB AUTO UPDATE ENGINE"
echo "========================================="
echo
echo "1) Backup GalaxyHub"
echo "2) Restore Latest Backup"
echo "3) Git Pull Update"
echo "4) Show Version"
echo "5) Check Git Status"
echo "0) Exit"
echo

read -r -p "Choose: " ch || exit 0

case "$ch" in

1)
DATE=$(date +%Y%m%d_%H%M%S)
if gh_backup "$BASE" "$BACKUP" "$BACKUP/galaxyhub_$DATE.tar.gz"; then
echo
echo "Backup Created:"
echo "$BACKUP/galaxyhub_$DATE.tar.gz"
else
echo "Backup failed."
fi
read -r -p "Press Enter..." _ || exit 0
;;

2)
LATEST=$(ls -t "$BACKUP"/*.tar.gz 2>/dev/null | head -1)

if [ -z "$LATEST" ]; then
    echo "No Backup Found."
else
    echo "Latest backup: $(basename "$LATEST")"
    read -r -p "Restore it over the current GalaxyHub folder? (y/N): " yn || exit 0
    if [ "$yn" = y ] || [ "$yn" = Y ]; then
        tar -xzf "$LATEST" -C "$(dirname "$BASE")" && { echo; echo "Restore Complete."; } || echo "Restore failed."
    else
        echo "Cancelled."
    fi
fi

read -r -p "Press Enter..." _ || exit 0
;;

3)
if [ -d "$BASE/.git" ]; then
    cd "$BASE" || { echo "Cannot open $BASE"; read -r -p "Press Enter..." _ || exit 0; continue; }
    if ! command -v git >/dev/null 2>&1; then
        echo "git is not installed. Run: pkg install git"
    elif [ -n "$(git status --porcelain 2>/dev/null)" ]; then
        echo "You have local changes. Commit or stash them first (menu 5 shows them)."
    else
        if gh_backup "$BASE" "$BACKUP" "$BACKUP/galaxyhub_before_update_$(date +%Y%m%d_%H%M%S).tar.gz"; then
            echo "Backed up first."
            git pull --ff-only
        else
            echo "Backup failed, so nothing was updated."
        fi
    fi
else
    echo
    echo "GalaxyHub is not a Git repository."
fi

read -r -p "Press Enter..." _ || exit 0
;;

4)
echo
if [ -f "$BASE/config/config.conf" ]; then
    grep VERSION "$BASE/config/config.conf"
else
    echo "Version information not found."
fi

read -r -p "Press Enter..." _ || exit 0
;;

5)
if [ -d "$BASE/.git" ] && command -v git >/dev/null 2>&1; then
    cd "$BASE" && git status
else
    echo
    echo "Not a Git repository."
fi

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

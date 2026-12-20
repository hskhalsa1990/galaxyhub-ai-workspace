#!/data/data/com.termux/files/usr/bin/bash

. "${GALAXYHUB_HOME:-$HOME/storage/shared/GalaxyHub}/core/safe.sh"

BASE="${GALAXYHUB_HOME:-$HOME/storage/shared/GalaxyHub}"
BACKUP="${GALAXYHUB_BACKUPS:-$HOME/storage/shared/GalaxyHub_Backups}"

mkdir -p "$BACKUP"

while true
do
clear
echo "===================================="
echo "     GALAXYHUB BACKUP MANAGER"
echo "===================================="
echo
echo "1) Create Backup"
echo "2) Restore Backup"
echo "3) List Backups"
echo "4) Delete Backup"
echo "0) Exit"
echo

read -r -p "Choice: " c || exit 0

case "$c" in

1)
FILE="$BACKUP/galaxyhub_$(date +%Y%m%d_%H%M%S).tar.gz"
if gh_backup "$BASE" "$BACKUP" "$FILE"; then
echo
echo "Backup Created:"
echo "$FILE"
else
echo "Backup failed."
fi
read -r _ || exit 0
;;

2)
ls "$BACKUP"
echo
read -r -p "Backup File: " f || exit 0
if gh_valid_name "$f" && [ -f "$BACKUP/$f" ]; then
  read -r -p "Restore $f over the current GalaxyHub folder? (y/N): " yn || exit 0
  if [ "$yn" = y ] || [ "$yn" = Y ]; then
    tar -xzf "$BACKUP/$f" -C "$(dirname "$BASE")" && echo "Restore Complete." || echo "Restore failed."
  else echo "Cancelled."; fi
else
  echo "No such backup."
fi
echo
read -r _ || exit 0
;;

3)
ls -lh "$BACKUP"
read -r _ || exit 0
;;

4)
ls "$BACKUP"
read -r -p "Delete: " f || exit 0
if gh_valid_name "$f" && [ -f "$BACKUP/$f" ]; then rm -f -- "$BACKUP/$f"; echo "Deleted."; else echo "No such backup."; fi
read -r _ || exit 0
;;

0)
exit
;;

*)
echo "Invalid Choice"
sleep 1
;;

esac
done

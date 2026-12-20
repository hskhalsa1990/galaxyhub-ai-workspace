#!/data/data/com.termux/files/usr/bin/bash

. "${GALAXYHUB_HOME:-$HOME/storage/shared/GalaxyHub}/core/safe.sh"

MODEL_DIR="${GALAXYHUB_HOME:-$HOME/storage/shared/GalaxyHub}/models"

mkdir -p "$MODEL_DIR"

while true
do
clear
echo "========================================="
echo "      GALAXYHUB AI MODEL MANAGER"
echo "========================================="
echo
echo "1) List Models"
echo "2) Create Model Folder"
echo "3) Model Information"
echo "4) Delete Model"
echo "5) Storage Usage"
echo "6) Search Models"
echo "0) Exit"
echo
read -r -p "Choose: " ch || exit 0

case "$ch" in

1)
clear
echo "Installed Models:"
ls -lh "$MODEL_DIR"
echo
read -r -p "Press Enter..." _ || exit 0
;;

2)
read -r -p "Model Name: " name || exit 0
if gh_valid_name "$name"; then mkdir -p "$MODEL_DIR/$name" && echo "Created: $name"; else echo "Invalid name (no folders, no leading dot)."; fi
read -r -p "Press Enter..." _ || exit 0
;;

3)
ls "$MODEL_DIR"
echo
read -r -p "Model Name: " name || exit 0
echo
if gh_valid_name "$name" && [ -d "$MODEL_DIR/$name" ]; then
du -sh "$MODEL_DIR/$name" 2>/dev/null
find "$MODEL_DIR/$name" 2>/dev/null
else echo "No such model."; fi
echo
read -r -p "Press Enter..." _ || exit 0
;;

4)
ls "$MODEL_DIR"
echo
read -r -p "Delete Model: " name || exit 0
if gh_valid_name "$name" && [ -d "$MODEL_DIR/$name" ]; then
  read -r -p "Delete model '$name' and all its files? (y/N): " yn || exit 0
  if [ "$yn" = y ] || [ "$yn" = Y ]; then rm -rf -- "$MODEL_DIR/$name"; echo "Deleted."; else echo "Kept."; fi
else echo "No such model."; fi
read -r -p "Press Enter..." _ || exit 0
;;

5)
echo
du -sh "$MODEL_DIR"
echo
read -r -p "Press Enter..." _ || exit 0
;;

6)
read -r -p "Keyword: " key || exit 0
find "$MODEL_DIR" -mindepth 1 -printf '%P\n' 2>/dev/null | grep -iF -- "$key" | head -200
echo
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

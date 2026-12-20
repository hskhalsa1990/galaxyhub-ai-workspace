#!/data/data/com.termux/files/usr/bin/bash

MODULE_DIR="${GALAXYHUB_HOME:-$HOME/storage/shared/GalaxyHub}/modules"

mkdir -p "$MODULE_DIR"

while true
do
clear
echo "========================================="
echo "      GALAXYHUB MODULE LOADER"
echo "========================================="
echo

mapfile -t modules < <(find "$MODULE_DIR" -maxdepth 1 -type f -name "*.sh" | sort)

if [ ${#modules[@]} -eq 0 ]; then
    echo "No modules found."
    echo
    read -r -p "Press Enter..." _ || exit 0
    exit 0
fi

for i in "${!modules[@]}"
do
    echo "$((i+1))) $(basename "${modules[$i]}" .sh)"
done

echo
echo "R) Reload Modules"
echo "0) Exit"
echo
read -r -p "Choose: " choice || exit 0

case "$choice" in
0|q|Q)
exit 0
;;

R|r)
continue
;;

*)
if [[ "$choice" =~ ^[0-9]+$ ]] && [ "$choice" -ge 1 ] && [ "$choice" -le "${#modules[@]}" ]; then
    bash "${modules[$((choice-1))]}"
else
    echo "Invalid Option"
    sleep 1
fi
;;
esac

done

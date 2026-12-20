#!/data/data/com.termux/files/usr/bin/bash

. "${GALAXYHUB_HOME:-$HOME/storage/shared/GalaxyHub}/core/safe.sh"

PLUGIN_DIR="${GALAXYHUB_HOME:-$HOME/storage/shared/GalaxyHub}/plugins"

mkdir -p "$PLUGIN_DIR"

while true
do
clear

echo "========================================="
echo "      GALAXYHUB PLUGIN SDK"
echo "========================================="
echo
echo "1) List Plugins"
echo "2) Run Plugin"
echo "3) Create Plugin"
echo "4) Delete Plugin"
echo "5) Plugin Information"
echo "0) Exit"
echo

read -r -p "Choose: " ch || exit 0

case "$ch" in

1)
echo
find "$PLUGIN_DIR" -maxdepth 1 -name "*.sh" -exec basename {} \;
echo
read -r -p "Press Enter..." _ || exit 0
;;

2)
echo
find "$PLUGIN_DIR" -maxdepth 1 -name "*.sh" -exec basename {} \;
echo
read -r -p "Plugin Name: " p || exit 0

if gh_valid_name "$p" && [ -f "$PLUGIN_DIR/$p" ]; then
    chmod +x "$PLUGIN_DIR/$p"
    bash "$PLUGIN_DIR/$p"
else
    echo
    echo "Plugin Not Found."
    read -r -p "Press Enter..." _ || exit 0
fi
;;

3)
read -r -p "Plugin Name: " p || exit 0

case "$p" in *.sh) ;; *) p="$p.sh" ;; esac
if ! gh_valid_name "$p"; then echo; echo "Invalid name (letters, digits, space, . - _)."; read -r -p "Press Enter..." _ || exit 0; continue; fi
if [ -e "$PLUGIN_DIR/$p" ]; then echo; echo "Already exists."; read -r -p "Press Enter..." _ || exit 0; continue; fi

cat > "$PLUGIN_DIR/$p" <<PLUGIN
#!/data/data/com.termux/files/usr/bin/bash

clear
echo "==========================="
echo "GalaxyHub Plugin"
echo "==========================="
echo
echo "Plugin: $p"
echo
read -r -p "Press Enter..." _ || exit 0
PLUGIN

chmod +x "$PLUGIN_DIR/$p"

echo
echo "Plugin Created."
read -r -p "Press Enter..." _ || exit 0
;;

4)
echo
find "$PLUGIN_DIR" -maxdepth 1 -name "*.sh" -exec basename {} \;
echo
read -r -p "Delete Plugin: " p || exit 0

if gh_valid_name "$p" && [ -f "$PLUGIN_DIR/$p" ]; then rm -f -- "$PLUGIN_DIR/$p"; echo; echo "Deleted."; else echo; echo "No such plugin."; fi
read -r -p "Press Enter..." _ || exit 0
;;

5)
echo
echo "Plugin Directory:"
echo "$PLUGIN_DIR"
echo
echo "Total Plugins:"
find "$PLUGIN_DIR" -name "*.sh" | wc -l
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

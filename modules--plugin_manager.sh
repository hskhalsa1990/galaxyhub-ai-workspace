#!/data/data/com.termux/files/usr/bin/bash

. "${GALAXYHUB_HOME:-$HOME/storage/shared/GalaxyHub}/core/safe.sh"

PYX=python3; command -v python3 >/dev/null 2>&1 || PYX=python
PLUGIN_DIR="${GALAXYHUB_HOME:-$HOME/storage/shared/GalaxyHub}/plugins"

while true
do
clear
echo "========================================="
echo "      GALAXYHUB PLUGIN MANAGER"
echo "========================================="
echo
echo "1) List Plugins"
echo "2) Run Bash Plugin"
echo "3) Run Python Plugin"
echo "4) Create Bash Plugin"
echo "5) Create Python Plugin"
echo "6) Delete Plugin"
echo "0) Exit"
echo
read -r -p "Choose: " ch || exit 0

case "$ch" in

1)
echo
find "$PLUGIN_DIR" -maxdepth 1 -type f
echo
read -r -p "Press Enter..." _ || exit 0
;;

2)
echo
ls "$PLUGIN_DIR"/*.sh 2>/dev/null
echo
read -r -p "Plugin name: " file || exit 0
if gh_valid_name "$file" && [ -f "$PLUGIN_DIR/$file" ]; then bash "$PLUGIN_DIR/$file"; else echo "No such plugin."; fi
read -r -p "Press Enter..." _ || exit 0
;;

3)
echo
ls "$PLUGIN_DIR"/*.py 2>/dev/null
echo
read -r -p "Plugin name: " file || exit 0
if gh_valid_name "$file" && [ -f "$PLUGIN_DIR/$file" ]; then "$PYX" "$PLUGIN_DIR/$file"; else echo "No such plugin."; fi
read -r -p "Press Enter..." _ || exit 0
;;

4)
read -r -p "Plugin name: " name || exit 0
if ! gh_valid_name "$name"; then echo "Invalid name (letters, digits, space, . - _)."
elif [ -e "$PLUGIN_DIR/$name.sh" ]; then echo "Already exists."
else
cat > "$PLUGIN_DIR/$name.sh" <<EOL
#!/data/data/com.termux/files/usr/bin/bash

echo "Hello from $name"
EOL
chmod +x "$PLUGIN_DIR/$name.sh"
echo "Created."
fi
read -r -p "Press Enter..." _ || exit 0
;;

5)
read -r -p "Plugin name: " name || exit 0
if ! gh_valid_name "$name"; then echo "Invalid name (letters, digits, space, . - _)."
elif [ -e "$PLUGIN_DIR/$name.py" ]; then echo "Already exists."
else
cat > "$PLUGIN_DIR/$name.py" <<EOL
print("Hello from $name")
EOL
echo "Created."
fi
read -r -p "Press Enter..." _ || exit 0
;;

6)
echo
find "$PLUGIN_DIR" -maxdepth 1 -type f
echo
read -r -p "Filename: " file || exit 0
if gh_valid_name "$file" && [ -f "$PLUGIN_DIR/$file" ]; then rm -f -- "$PLUGIN_DIR/$file"; echo "Deleted."; else echo "No such plugin."; fi
read -r -p "Press Enter..." _ || exit 0
;;

0)
exit
;;

*)
echo "Invalid option"
sleep 1
;;

esac

done

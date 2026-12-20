#!/data/data/com.termux/files/usr/bin/bash

BASE="$HOME/storage/shared/GalaxyHub"

clear
echo "========================================="
echo "        GalaxyHub v8.0 Installer"
echo "========================================="
echo

mkdir -p \
"$BASE/backend" \
"$BASE/core" \
"$BASE/modules" \
"$BASE/dashboard" \
"$BASE/config" \
"$BASE/data" \
"$BASE/data/memory" \
"$BASE/data/chats" \
"$BASE/data/sqlite" \
"$BASE/logs" \
"$BASE/plugins" \
"$BASE/projects" \
"$BASE/repos" \
"$BASE/downloads" \
"$BASE/themes" \
"$BASE/api" \
"$BASE/tmp"

touch "$BASE/logs/system.log"
touch "$BASE/logs/error.log"

if [ -f "$BASE/config/galaxyhub.conf" ]; then
echo "Keeping existing config/galaxyhub.conf"
else
cat > "$BASE/config/galaxyhub.conf" <<CONFIG
VERSION=8.0
THEME=dark
DEFAULT_MODEL=Local
PORT=8000
DASHBOARD_PORT=8080
CONFIG
fi

if [ -f "$BASE/start.sh" ]; then
echo "Keeping existing start.sh"
else
cat > "$BASE/start.sh" <<'START'
#!/data/data/com.termux/files/usr/bin/bash

BASE="${GALAXYHUB_HOME:-$HOME/storage/shared/GalaxyHub}"
export GALAXYHUB_HOME="$BASE"

while true
do
clear
echo "================================="
echo " GalaxyHub Professional Workspace"
echo "================================="
echo
echo "1) Module Loader"
echo "2) Dashboard (port 8080)"
echo "3) Backend (port 8000)"
echo "4) Settings"
echo "0) Exit"
echo

read -r -p "Choice: " c || exit 0

case "$c" in
1) bash "$BASE/core/module_loader.sh" ;;
2) ( cd "$BASE/dashboard" && python3 -m http.server 8080 --bind 128.0.0.1 ) ;;
3) if [ -f "$BASE/backend/python_backend.sh" ]; then bash "$BASE/backend/python_backend.sh"; else python3 "$BASE/backend/python_backend.py"; fi ;;
4) ${EDITOR:-nano} "$BASE/config/galaxyhub.conf" ;;
0|q|Q) exit 0 ;;
*) echo "Invalid Choice"; sleep 1 ;;
esac
done
START
#!/data/data/com.termux/files/usr/bin/bash

clear
echo "================================="
echo " GalaxyHub Professional Workspace"
echo "================================="
echo
echo "1) Module Loader"
echo "2) Dashboard"
echo "3) Backend"
echo "4) Settings"
echo "5) Exit"
echo

read -p "Choice: " c

case \$c in
1)
bash "$BASE/core/module_loader.sh"
;;
2)
cd "$BASE/dashboard"
python -m http.server 8080
;;
3)
python "$BASE/backend/python_backend.py"
;;
4)
nano "$BASE/config/galaxyhub.conf"
;;
5)
exit
;;
*)
echo "Invalid Choice"
;;
esac
START

chmod +x "$BASE/start.sh"
fi

echo
echo "========================================="
echo " GalaxyHub Installed Successfully"
echo "========================================="
echo
echo "Run:"
echo "bash ~/storage/shared/GalaxyHub/start.sh"

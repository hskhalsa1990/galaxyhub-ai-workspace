#!/data/data/com.termux/files/usr/bin/bash

. "${GALAXYHUB_HOME:-$HOME/storage/shared/GalaxyHub}/core/safe.sh"

CONFIG="${GALAXYHUB_HOME:-$HOME/storage/shared/GalaxyHub}/config/theme.conf"
mkdir -p "$(dirname "$CONFIG")"

[ -f "$CONFIG" ] || echo "THEME=dark" > "$CONFIG"

while true
do
clear
echo "===== GALAXYHUB THEME MANAGER ====="
echo
echo "Current: $(grep -E '^THEME=' "$CONFIG" | head -1 | cut -d= -f2)"
echo
echo "1) Dark"
echo "2) Light"
echo "3) Quiet Luxury"
echo "4) Old Money"
echo "0) Exit"
echo
read -r -p "Choice: " c || exit 0

case "$c" in
1) gh_set_theme dark ;;
2) gh_set_theme light ;;
3) gh_set_theme quiet-luxury ;;
4) gh_set_theme old-money ;;
0|q|Q) exit 0 ;;
*) echo "Invalid Choice"; sleep 1 ;;
esac
done

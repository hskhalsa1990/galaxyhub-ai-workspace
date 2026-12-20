#!/data/data/com.termux/files/usr/bin/bash

# Termux package names: lowercase letters, digits, + . _ - ; never a leading dash.
valid_pkg() {
    case "$1" in ""|-*|*[!a-z0-9+._-]*) return 1 ;; esac
    [ "${#1}" -le 80 ]
}

if ! command -v pkg >/dev/null 2>&1; then
    echo "pkg was not found. The Package Manager works inside Termux only."
    read -r -p "Press Enter..." _ || true
    exit 1
fi

while true
do
clear
echo "========== PACKAGE MANAGER =========="
echo
echo "1) Update Packages"
echo "2) Upgrade Packages"
echo "3) Install Package"
echo "4) Remove Package"
echo "5) Search Package"
echo "0) Exit"
echo

read -r -p "Choice: " c || exit 0

case "$c" in

1)
pkg update
read -r -p "Press Enter..." _ || exit 0
;;

2)
pkg upgrade -y
read -r -p "Press Enter..." _ || exit 0
;;

3)
read -r -p "Package: " p || exit 0
if valid_pkg "$p"; then pkg install -- "$p"; else echo "Invalid package name (lowercase letters, digits, + . _ -)."; fi
read -r -p "Press Enter..." _ || exit 0
;;

4)
read -r -p "Package: " p || exit 0
if valid_pkg "$p"; then
  read -r -p "Uninstall $p? (y/N): " yn || exit 0
  if [ "$yn" = y ] || [ "$yn" = Y ]; then pkg uninstall -- "$p"; else echo "Kept."; fi
else echo "Invalid package name (lowercase letters, digits, + . _ -)."; fi
read -r -p "Press Enter..." _ || exit 0
;;

5)
read -r -p "Keyword: " p || exit 0
case "$p" in ""|-*) echo "Enter a search word (not starting with -)." ;; *) pkg search -- "$p" ;; esac
read -r _ || exit 0
;;

0|q|Q)
exit 0
;;

*)
echo "Invalid Choice"
sleep 1
;;

esac

done

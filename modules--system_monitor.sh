#!/data/data/com.termux/files/usr/bin/bash

while true
do
clear
echo "========================================="
echo "      GALAXYHUB SYSTEM MONITOR"
echo "========================================="
echo
echo "1) Device Information"
echo "2) Memory Usage"
echo "3) Storage Usage"
echo "4) CPU Information"
echo "5) Battery Status"
echo "6) Network Information"
echo "7) Termux Information"
echo "0) Exit"
echo
read -r -p "Choose: " ch || exit 0

case "$ch" in

1)
clear
echo "===== DEVICE ====="
if command -v getprop >/dev/null 2>&1; then
getprop ro.product.manufacturer
getprop ro.product.model
getprop ro.build.version.release
else
uname -a
fi
echo
read -r -p "Press Enter..." _ || exit 0
;;

2)
clear
echo "===== MEMORY ====="
{ free -h 2>/dev/null || echo "free not available."; }
echo
read -r -p "Press Enter..." _ || exit 0
;;

3)
clear
echo "===== STORAGE ====="
df -h
echo
read -r -p "Press Enter..." _ || exit 0
;;

4)
clear
echo "===== CPU ====="
lscpu 2>/dev/null || cat /proc/cpuinfo
echo
read -r -p "Press Enter..." _ || exit 0
;;

5)
clear
echo "===== BATTERY ====="
termux-battery-status 2>/dev/null || echo "Install: pkg install termux-api"
echo
read -r -p "Press Enter..." _ || exit 0
;;

6)
clear
echo "===== NETWORK ====="
{ ip addr 2>/dev/null || ifconfig 2>/dev/null || echo "No ip or ifconfig command."; }
echo
read -r -p "Press Enter..." _ || exit 0
;;

7)
clear
echo "===== TERMUX ====="
echo "Home : $HOME"
echo "Shell: $SHELL"
echo
if command -v pkg >/dev/null 2>&1; then pkg list-installed 2>/dev/null | head -100; else echo "pkg not available (not Termux)."; fi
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

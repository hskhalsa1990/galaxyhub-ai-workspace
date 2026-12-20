#!/data/data/com.termux/files/usr/bin/bash

LOGDIR="${GALAXYHUB_HOME:-$HOME/storage/shared/GalaxyHub}/logs"
SYSLOG="$LOGDIR/system.log"
ERRLOG="$LOGDIR/error.log"

mkdir -p "$LOGDIR"

touch "$SYSLOG"
touch "$ERRLOG"

while true
do
clear

echo "======================================"
echo "      GALAXYHUB LOGGING ENGINE"
echo "======================================"
echo
echo "1) View System Log"
echo "2) View Error Log"
echo "3) Add Test Log"
echo "4) Clear System Log"
echo "5) Clear Error Log"
echo "6) Log Statistics"
echo "0) Exit"
echo

read -r -p "Choice: " c || exit 0

case "$c" in

1)
less "$SYSLOG"
;;

2)
less "$ERRLOG"
;;

3)
echo "$(date) : Test log entry" >> "$SYSLOG"
echo "Log Added."
read -r -p "Press Enter..." _ || exit 0
;;

4)
read -r -p "Clear the system log? (y/N): " yn || exit 0
if [ "$yn" = y ] || [ "$yn" = Y ]; then : > "$SYSLOG"; echo "System Log Cleared."; else echo "Kept."; fi
read -r -p "Press Enter..." _ || exit 0
;;

5)
read -r -p "Clear the error log? (y/N): " yn || exit 0
if [ "$yn" = y ] || [ "$yn" = Y ]; then : > "$ERRLOG"; echo "Error Log Cleared."; else echo "Kept."; fi
read -r -p "Press Enter..." _ || exit 0
;;

6)
echo
echo "System Log Lines : $(wc -l < "$SYSLOG")"
echo "Error Log Lines  : $(wc -l < "$ERRLOG")"
echo
read -r -p "Press Enter..." _ || exit 0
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

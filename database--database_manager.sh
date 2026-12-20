#!/data/data/com.termux/files/usr/bin/bash

DB="${GALAXYHUB_HOME:-$HOME/storage/shared/GalaxyHub}/database/galaxyhub.db"

init_db() {
sqlite3 "$DB" <<SQL
CREATE TABLE IF NOT EXISTS notes(
id INTEGER PRIMARY KEY AUTOINCREMENT,
title TEXT,
content TEXT,
created_at TEXT
);

CREATE TABLE IF NOT EXISTS prompts(
id INTEGER PRIMARY KEY AUTOINCREMENT,
name TEXT,
prompt TEXT,
created_at TEXT
);

CREATE TABLE IF NOT EXISTS logs(
id INTEGER PRIMARY KEY AUTOINCREMENT,
message TEXT,
created_at TEXT
);

CREATE TABLE IF NOT EXISTS projects(
id INTEGER PRIMARY KEY AUTOINCREMENT,
name TEXT,
path TEXT
);
SQL
}

if ! command -v sqlite3 >/dev/null 2>&1; then
    echo "sqlite3 is not installed. Run: pkg install sqlite"
    exit 1
fi

mkdir -p "$(dirname "$DB")"
init_db

pause() { read -r -p "Press Enter..." _ || exit 0; }

while true
do
clear
echo "========================================="
echo "      GALAXYHUB DATABASE MANAGER"
echo "========================================="
echo
echo "1) Database Info"
echo "2) Show Tables"
echo "3) Backup Database"
echo "4) Vacuum Database"
echo "5) Open SQLite Console"
echo "0) Exit"
echo

read -r -p "Choose: " ch || exit 0

case "$ch" in

1)
echo
ls -lh "$DB"
echo
sqlite3 "$DB" "PRAGMA integrity_check;"
echo
pause
;;

2)
echo
sqlite3 "$DB" ".tables"
echo
pause
;;

3)
B="$DB.$(date +%Y%m%d_%H%M%S).backup"
if cp -- "$DB" "$B"; then echo "Backup created: $B"; else echo "Backup failed."; fi
pause
;;

4)
sqlite3 "$DB" "VACUUM;"
echo "Database Optimized."
pause
;;

5)
sqlite3 "$DB"
;;

0|q|Q)
exit 0
;;

*)
echo "Invalid Option"
sleep 1
;;

esac

done

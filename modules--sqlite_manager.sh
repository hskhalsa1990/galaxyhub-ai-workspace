#!/data/data/com.termux/files/usr/bin/bash

DB="${GALAXYHUB_HOME:-$HOME/storage/shared/GalaxyHub}/data/sqlite/galaxyhub.db"

mkdir -p "$(dirname "$DB")"

if ! command -v sqlite3 >/dev/null 2>&1; then
    echo "sqlite3 is not installed. Run: pkg install sqlite"
    exit 1
fi

init_db() {
sqlite3 "$DB" <<SQL
CREATE TABLE memories(
id INTEGER PRIMARY KEY AUTOINCREMENT,
title TEXT,
content TEXT,
created DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE settings(
key TEXT PRIMARY KEY,
value TEXT
);

CREATE TABLE chats(
id INTEGER PRIMARY KEY AUTOINCREMENT,
role TEXT,
message TEXT,
created DATETIME DEFAULT CURRENT_TIMESTAMP
);
SQL
}

[ -f "$DB" ] || init_db

while true
do
clear

echo "========================================"
echo "     GALAXYHUB SQLITE MANAGER"
echo "========================================"
echo
echo "1) Database Information"
echo "2) List Tables"
echo "3) Backup Database"
echo "4) Open SQLite Console"
echo "5) Vacuum Database"
echo "6) Reset Database"
echo "0) Exit"
echo

read -r -p "Choice: " c || exit 0

case "$c" in

1)
echo
ls -lh "$DB"
echo
sqlite3 "$DB" ".tables"
echo
read -r -p "Press Enter..." _ || exit 0
;;

2)
sqlite3 "$DB" ".tables"
echo
read -r -p "Press Enter..." _ || exit 0
;;

3)
B="$DB.$(date +%Y%m%d_%H%M%S).backup"
if cp -- "$DB" "$B"; then echo "Backup Created:"; echo "$B"; else echo "Backup failed."; fi
read -r -p "Press Enter..." _ || exit 0
;;

4)
sqlite3 "$DB"
;;

5)
sqlite3 "$DB" "VACUUM;"
echo
echo "Database Optimized."
read -r -p "Press Enter..." _ || exit 0
;;

6)
read -r -p "This deletes ALL data in the database (a backup copy is kept). Type RESET to continue: " yn || exit 0
if [ "$yn" != RESET ]; then echo "Cancelled."; read -r -p "Press Enter..." _ || exit 0; continue; fi
B="$DB.before_reset.$(date +%Y%m%d_%H%M%S).backup"
if ! cp -- "$DB" "$B"; then
  echo "Could not make the safety copy, so nothing was deleted."
else
  rm -f -- "$DB"
  init_db
  echo
  echo "Database Reset Complete. Old data: $B"
fi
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

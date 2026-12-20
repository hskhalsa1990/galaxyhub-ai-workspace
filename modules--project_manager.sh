#!/data/data/com.termux/files/usr/bin/bash

# Project Manager: lists each folder in projects/ with its title and basic facts.
BASE="${GALAXYHUB_HOME:-$HOME/storage/shared/GalaxyHub}"
PROJECTS="$BASE/projects"
mkdir -p "$PROJECTS"

project_dirs() { find "$PROJECTS" -mindepth 1 -maxdepth 1 -type d | sort; }

show_projects() {
    local i=0 d title tests nb
    while IFS= read -r d; do
        i=$((i+1))
        title=$(grep -m1 '^# ' "$d/README.md" 2>/dev/null | sed 's/^# //')
        tests=$(find "$d/tests" -maxdepth 1 -name 'test_*.py' 2>/dev/null | wc -l)
        nb=$(find "$d" -name '*.ipynb' 2>/dev/null | wc -l)
        echo "$i) $(basename "$d")"
        echo "     ${title:-(no README title)}"
        echo "     tests: $tests   notebooks: $nb"
    done < <(project_dirs)
    [ $i -eq 0 ] && echo "No projects found in $PROJECTS."
}

show_details() {
    local n d
    read -r -p "Number: " n || return
    d=""
    # Only digits go into sed: anything else typed here could be read as a sed command.
    [[ "$n" =~ ^[1-9][0-9]{0,5}$ ]] && d=$(project_dirs | sed -n "${n}p")
    if [ -n "$d" ]; then
        echo "Path: $d"
        echo; head -20 "$d/README.md" 2>/dev/null || echo "(no README.md)"
    else
        echo "No such project."
    fi
    echo; read -r -p "Press Enter..." _ || true
}

while true
do
clear
echo "======================================"
echo "           PROJECT MANAGER"
echo "======================================"
echo
show_projects
echo
echo "d) Show details"
echo "0) Exit"
echo
read -r -p "Choose: " c || exit 0
case "$c" in
d|D) show_details ;;
0|q|Q) exit 0 ;;
*) echo "Invalid Option"; sleep 1 ;;
esac
done

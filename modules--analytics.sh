#!/data/data/com.termux/files/usr/bin/bash

BASE="${GALAXYHUB_HOME:-$HOME/storage/shared/GalaxyHub}"

# count PATTERN: files matching PATTERN, skipping third-party and generated folders.
count() {
    find "$BASE" \( -path "*/repos" -o -path "*/.git" -o -path "*/node_modules" -o -path "*/venv" -o -path "*/__pycache__" \) -prune \
        -o -type f -name "$1" -print 2>/dev/null | wc -l
}

clear
echo "========== GALAXYHUB ANALYTICS =========="
echo "(repos/, .git, venv and node_modules are not counted)"
echo

echo "Shell Scripts : $(count '*.sh')"
echo "Python Files  : $(count '*.py')"
echo "HTML Files    : $(count '*.html')"
echo "Markdown      : $(count '*.md')"
echo
echo "Modules       : $(find "$BASE/modules" -type f 2>/dev/null | wc -l)"
echo "Projects      : $(find "$BASE/projects" -mindepth 1 -maxdepth 1 -type d 2>/dev/null | wc -l)"
echo "Plugins       : $(find "$BASE/plugins" -type f 2>/dev/null | wc -l)"
echo
du -sh "$BASE" 2>/dev/null
echo
read -r -p "Press Enter..." _ || exit 0

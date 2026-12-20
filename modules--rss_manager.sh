#!/data/data/com.termux/files/usr/bin/bash

# RSS Manager: keep a list of feeds and show the latest items from each.
BASE="${GALAXYHUB_HOME:-$HOME/storage/shared/GalaxyHub}"
RSS_DIR="$BASE/data/rss"
FEEDS="$RSS_DIR/feeds.txt"
mkdir -p "$RSS_DIR"; touch "$FEEDS"

# Parses RSS 2.0 and Atom feeds with the standard library. Prints "title<TAB>link" lines.
read_feed() {
    python3 - "$1" "$2" << 'PY'
import re, sys, urllib.request, xml.etree.ElementTree as ET
url, limit = sys.argv[1], int(sys.argv[2])
MAX = 2_000_000  # a feed larger than this is refused
# Feeds are untrusted text: drop control characters (including ESC) so they cannot drive the terminal.
CTRL = re.compile(r'[\x00-\x1f\x7f-\x9f]')
def clean(t): return CTRL.sub(' ', t or '').strip()
try:
    with urllib.request.urlopen(url, timeout=15) as r:
        data = r.read(MAX + 1)
    if len(data) > MAX:
        raise ValueError('feed is larger than 2 MB')
    root = ET.fromstring(data)
except Exception as e:
    print(f"ERROR\t{clean(str(e))}"); sys.exit(0)
def local(tag): return tag.rsplit('}', 1)[-1]
items = [el for el in root.iter() if local(el.tag) in ('item', 'entry')][:limit]
for it in items:
    title = link = ''
    for child in it:
        name = local(child.tag)
        if name == 'title' and child.text: title = clean(child.text)
        if name == 'link':
            link = clean(child.text) or clean(child.get('href', ''))
    print(f"{title}\t{link}")
PY
}

add_feed() {
    local url
    read -r -p "Feed URL (http, https or file): " url || return
    case "$url" in
        *[[:space:]]*|*[[:cntrl:]]*) echo "URL must not contain spaces."; sleep 2; return ;;
        http://*|https://*|file://*) ;;
        *) echo "URL must start with http://, https:// or file://."; sleep 2; return ;;
    esac
    grep -qxF "$url" "$FEEDS" && { echo "Already added."; sleep 1; return; }
    echo "$url" >> "$FEEDS"; echo "Added."; sleep 1
}

list_feeds() { local i=0; while IFS= read -r u; do i=$((i+1)); echo "$i) $u"; done < "$FEEDS"; [ $i -eq 0 ] && echo "No feeds yet."; }

read_latest() {
    local u res n=5
    [ -s "$FEEDS" ] || { echo "No feeds yet."; return; }
    while IFS= read -r u; do
        echo "== $u"
        res=$(read_feed "$u" "$n")
        if [[ "$res" == ERROR* ]]; then echo "  could not read: ${res#ERROR	}"; continue; fi
        [ -z "$res" ] && { echo "  (no items)"; continue; }
        while IFS=$'\t' read -r t l; do echo "  - $t"; [ -n "$l" ] && echo "    $l"; done <<< "$res"
    done < "$FEEDS"
}

remove_feed() {
    local n tmp
    list_feeds; read -r -p "Number to remove: " n || return
    [[ "$n" =~ ^[0-9]+$ ]] && [ "$n" -ge 1 ] && [ "$n" -le "$(wc -l < "$FEEDS")" ] || { echo "No such feed."; sleep 1; return; }
    tmp=$(mktemp); sed "${n}d" "$FEEDS" > "$tmp" && mv "$tmp" "$FEEDS"; echo "Removed."; sleep 1
}

while true
do
clear
echo "======================================"
echo "            RSS MANAGER"
echo "======================================"
echo
echo "1) Add feed"
echo "2) List feeds"
echo "3) Read latest items"
echo "4) Remove feed"
echo "0) Exit"
echo
read -r -p "Choose: " c || exit 0
case "$c" in
1) add_feed ;;
2) clear; list_feeds; echo; read -r -p "Press Enter..." _ || exit 0 ;;
3) clear; read_latest; echo; read -r -p "Press Enter..." _ || exit 0 ;;
4) remove_feed ;;
0) exit 0 ;;
*) echo "Invalid Option"; sleep 1 ;;
esac
done

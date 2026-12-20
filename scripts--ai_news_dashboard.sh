#!/data/data/com.termux/files/usr/bin/bash
# Downloads a few AI news feeds into $NEWS_DIR (default ~/KnowledgeHub/News).

NEWS_DIR="${NEWS_DIR:-$HOME/KnowledgeHub/News}"

if ! command -v wget >/dev/null 2>&1; then
    if command -v pkg >/dev/null 2>&1; then pkg install -y wget; else echo "wget is required."; exit 1; fi
fi

mkdir -p "$NEWS_DIR"
cd "$NEWS_DIR" || exit 1

echo "Downloading latest feeds into $NEWS_DIR ..."

ok=0; failed=0
fetch() {   # fetch FILE URL: download to a temp name, keep only complete downloads
    if wget -q -O "$1.part" "$2"; then mv -f "$1.part" "$1"; ok=$((ok+1))
    else rm -f "$1.part"; echo "  failed: $2"; failed=$((failed+1)); fi
}

fetch github_trending.xml https://github.com/trending.atom
fetch hackernews.xml https://hnrss.org/frontpage
fetch arxiv_ai.xml https://rss.arxiv.org/rss/cs.AI
fetch google_ai.xml https://blog.google/technology/ai/rss/
fetch microsoft_ai.xml https://news.microsoft.com/source/topics/ai/feed/
fetch nvidia.xml https://blogs.nvidia.com/feed/

echo
echo "=================================="
echo " Galaxy Knowledge Hub"
echo " Feeds updated: $ok   Failed: $failed"
echo "=================================="
echo
ls -lh
echo
echo "Location: $NEWS_DIR"
[ "$failed" -eq 0 ]

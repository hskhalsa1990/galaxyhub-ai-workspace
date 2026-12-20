#!/usr/bin/env python3
"""Rebuild the original GalaxyHub folder tree from this flat repository.

Usage:   python3 rebuild_tree.py [DEST]        (default DEST: ./GalaxyHub)
         python3 rebuild_tree.py --force DEST  (allow a non-empty DEST)

Every line of MANIFEST.tsv maps a flat file name to its original path. The script copies each
file to that path, marks *.sh files executable, and creates the empty runtime folders the
scripts expect. Python standard library only.
"""
import os, shutil, stat, sys

HERE = os.path.dirname(os.path.abspath(__file__))
EMPTY_DIRS = ['api', 'backend/api', 'backend/python', 'backup', 'cache', 'dashboard/assets', 'dashboard/html', 'data/memory', 'data/prompts', 'data/sqlite', 'docs', 'knowledge/ai', 'knowledge/categories', 'knowledge/github', 'knowledge/google', 'knowledge/linux', 'knowledge/microsoft', 'knowledge/notes', 'knowledge/nvidia', 'knowledge/termux', 'news/json', 'news/rss', 'news/xml', 'rss', 'temp', 'templates', 'themes', 'tmp', 'repos']


def main(argv):
    force = "--force" in argv
    args = [a for a in argv if not a.startswith("--")]
    dest = os.path.abspath(args[0]) if args else os.path.join(os.getcwd(), "GalaxyHub")
    if os.path.exists(dest) and os.listdir(dest) and not force:
        print("Refusing to use non-empty folder: %s (use --force to override)" % dest)
        return 1
    count = 0
    with open(os.path.join(HERE, "MANIFEST.tsv"), encoding="utf-8") as fh:
        for line in fh:
            line = line.rstrip("\n")
            if not line or line.startswith("#"):
                continue
            flat, _, orig = line.partition("\t")
            src = os.path.join(HERE, flat)
            if not os.path.isfile(src):
                print("Missing flat file: %s" % flat)
                return 2
            if orig.startswith("/") or ".." in orig.split("/"):
                print("Unsafe path in manifest: %s" % orig)
                return 2
            target = os.path.join(dest, *orig.split("/"))
            os.makedirs(os.path.dirname(target), exist_ok=True)
            shutil.copyfile(src, target)
            mode = 0o755 if orig.endswith(".sh") else 0o644
            os.chmod(target, mode)
            count += 1
    for d in EMPTY_DIRS:
        os.makedirs(os.path.join(dest, d), exist_ok=True)
    print("Rebuilt %d files into %s" % (count, dest))
    print("Next:  cd %s && export GALAXYHUB_HOME=\"$PWD\" && bash start.sh" % dest)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

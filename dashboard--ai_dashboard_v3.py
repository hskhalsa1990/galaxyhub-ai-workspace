#!/usr/bin/env python3
"""GalaxyHub terminal dashboard (v3.1).

Every menu entry runs the real module from modules/. Set GALAXYHUB_HOME to use another folder.
Needs the 'rich' package for colours; without it a plain-text menu is used.
"""

import os
import shutil
import subprocess
from datetime import datetime

BASE = os.environ.get("GALAXYHUB_HOME") or os.path.expanduser("~/storage/shared/GalaxyHub")

SAMPLE_PROMPTS = {
    "1": ("Quiet Luxury Aesthetic",
          "A minimalist, ultra-premium editorial photograph featuring high-end tailored presence, structured clean silhouettes, neutral tones, muted beige and charcoal color palette, cinematic lighting, sophisticated textures, high fashion look."),
    "2": ("Modern Samurai Cyberpunk",
          "A futuristic cyber-samurai standing in a neon-lit cyberpunk street, traditional tech-wear armor blended with sleek modern design, katana with glowing accents, moody rain, atmospheric lighting, high-end concept art."),
    "3": ("European Editorial Fashion",
          "European street fashion editorial photography, captured on 35mm film, high contrast, elegant tailored overcoat, cobblestone street background, soft overcast daylight, high fashion magazine aesthetic."),
}

# menu key -> (label, module name)
MODULES = {
    "1": ("AI News (RSS Manager)", "rss_manager"),
    "2": ("GitHub", "github_manager"),
    "3": ("RSS Reader", "rss_manager"),
    "4": ("Prompt Library", "prompt_library"),
    "5": ("Local AI Models", "model_manager"),
    "6": ("Settings", "settings"),
}

try:
    from rich.console import Console
    from rich.panel import Panel
    console = Console(color_system="truecolor")
except ImportError:  # plain-text fallback
    console = None
    Panel = None


def say(text, style=None):
    """Print text; markup is only used when rich is available."""
    if console:
        console.print(text if style is None else "[%s]%s[/%s]" % (style, text, style))
    else:
        import re
        print(re.sub(r"\[/?[a-z ]+\]", "", text))


def ask(prompt):
    """Read a line; end of input or Ctrl+C returns None."""
    try:
        return input(prompt)
    except (EOFError, KeyboardInterrupt):
        print()
        return None


def clear():
    if shutil.which("clear"):
        subprocess.run(["clear"])


def run_module(name):
    path = os.path.join(BASE, "modules", name + ".sh")
    if not os.path.isfile(path):
        say("Module '%s' not found in %s/modules" % (name, BASE), "red")
        ask("Press Enter...")
        return
    env = dict(os.environ, GALAXYHUB_HOME=BASE)
    subprocess.run(["bash", path], env=env)


def sample_prompts():
    while True:
        clear()
        say("GalaxyHub sample image prompts", "bold green")
        for key, (title, _) in SAMPLE_PROMPTS.items():
            say("%s. %s" % (key, title))
        say("0. Back to Main Menu")
        choice = ask("\nSelect a prompt to view (or 0 to go back): ")
        if choice is None or choice == "0":
            return
        if choice in SAMPLE_PROMPTS:
            clear()
            title, text = SAMPLE_PROMPTS[choice]
            say(title, "bold magenta")
            say("\nPrompt: " + text)
            if ask("\nPress Enter to go back...") is None:
                return


def header():
    now = datetime.now()
    body = (
        "GalaxyHub AI Dashboard v3.1\n\n"
        "Date : %s\nTime : %s\n\n" % (now.strftime("%d-%m-%Y"), now.strftime("%H:%M:%S"))
        + "\n".join("%s. %s" % (k, v[0]) for k, v in MODULES.items())
        + "\n7. Sample image prompts\n0. Exit\n"
    )
    if console:
        console.print(Panel.fit(body))
    else:
        print(body)


def main():
    while True:
        clear()
        header()
        choice = ask("\nSelect Option : ")
        if choice is None or choice in ("0", "q", "Q"):
            return
        if choice in MODULES:
            run_module(MODULES[choice][1])
        elif choice == "7":
            sample_prompts()
        else:
            say("Invalid Option", "red")
            if ask("Press Enter...") is None:
                return


if __name__ == "__main__":
    main()

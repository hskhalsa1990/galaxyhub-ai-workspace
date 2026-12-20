#!/usr/bin/env python3
"""GalaxyHub chat client (standard library only).

Talks to a local Ollama server or to OpenRouter. The notes kept by the AI Memory
module (data/memory/ai_context.md) are sent as the system prompt, so the model
sees them. Transcripts are saved as Markdown in data/chats/.

Usage:
    chat_client.py ollama     [--model M] [--no-memory]
    chat_client.py openrouter [--model M] [--no-memory]
    chat_client.py ollama --once "question"     # one answer, then exit

Environment:
    GALAXYHUB_HOME     base folder (default ~/storage/shared/GalaxyHub)
    OLLAMA_URL         default http://127.0.0.1:11434
    OPENROUTER_URL     default https://openrouter.ai/api/v1
    OPENROUTER_KEY     API key (otherwise read from config/openrouter.conf)
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime

BASE = os.environ.get("GALAXYHUB_HOME") or os.path.expanduser("~/storage/shared/GalaxyHub")
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
OPENROUTER_URL = os.environ.get("OPENROUTER_URL", "https://openrouter.ai/api/v1").rstrip("/")
DEFAULT_MODELS = {"ollama": "llama3.2", "openrouter": "openrouter/auto"}
MAX_MEMORY_CHARS = 6000  # keep the system prompt small enough for phone-sized models
TIMEOUT = 300


def read_conf_value(path, key):
    """Read KEY=value or KEY="value" from a file without executing it."""
    try:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line.startswith(key + "="):
                    return line.split("=", 1)[1].strip().strip('"').strip("'")
    except OSError:
        pass
    return ""


def load_memory():
    path = os.path.join(BASE, "data", "memory", "ai_context.md")
    try:
        with open(path, encoding="utf-8") as fh:
            text = fh.read().strip()
    except OSError:
        return ""
    # Only the header is present when there are no notes: nothing worth sending.
    if not any(line.startswith("- [") for line in text.splitlines()):
        return ""
    if len(text) > MAX_MEMORY_CHARS:
        # Keep the newest notes (they are appended at the end).
        text = text[:200].split("\n\n")[0] + "\n\n" + text[-MAX_MEMORY_CHARS:]
    return text


def build_messages(history, use_memory):
    msgs = []
    memory = load_memory() if use_memory else ""
    if memory:
        msgs.append({"role": "system", "content": memory})
    return msgs + history


def _post(url, payload, headers):
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    return urllib.request.urlopen(req, timeout=TIMEOUT)


def ask_ollama(model, messages):
    with _post(OLLAMA_URL + "/api/chat",
               {"model": model, "messages": messages, "stream": False},
               {"Content-Type": "application/json"}) as resp:
        body = json.load(resp)
    return body.get("message", {}).get("content", "").strip()


def get_openrouter_key():
    return os.environ.get("OPENROUTER_KEY") or read_conf_value(
        os.path.join(BASE, "config", "openrouter.conf"), "OPENROUTER_KEY")


def key_url_is_safe(url):
    """The API key may only go to https, or to this machine (for testing with a local server)."""
    parts = urllib.parse.urlsplit(url)
    return parts.scheme == "https" or (
        parts.scheme == "http" and parts.hostname in ("127.0.0.1", "localhost", "::1"))


def ask_openrouter(model, messages):
    key = get_openrouter_key()
    if not key:
        raise RuntimeError("No OpenRouter key. Set one in the OpenRouter menu first.")
    if not key_url_is_safe(OPENROUTER_URL):
        raise RuntimeError("Refusing to send the OpenRouter key to %s: the URL must start with "
                           "https://" % OPENROUTER_URL)
    with _post(OPENROUTER_URL + "/chat/completions",
               {"model": model, "messages": messages},
               {"Content-Type": "application/json",
                "Authorization": "Bearer " + key,
                "X-Title": "GalaxyHub"}) as resp:
        body = json.load(resp)
    choices = body.get("choices") or []
    if not choices:
        raise RuntimeError("OpenRouter returned no answer: " + json.dumps(body.get("error", body))[:300])
    return (choices[0].get("message", {}).get("content") or "").strip()


def explain_error(exc, provider):
    if isinstance(exc, urllib.error.HTTPError):
        try:
            detail = exc.read().decode("utf-8", "replace")[:300]
        except Exception:  # noqa: BLE001
            detail = ""
        return "%s answered HTTP %s. %s" % (provider, exc.code, detail)
    if isinstance(exc, urllib.error.URLError):
        if provider == "ollama":
            return "Cannot reach Ollama at %s. Start it with: ollama serve" % OLLAMA_URL
        return "Cannot reach OpenRouter (%s)." % exc.reason
    return str(exc)


def save_transcript(provider, model, history):
    if not history:
        return None
    folder = os.path.join(BASE, "data", "chats")
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, datetime.now().strftime("%Y%m%d_%H%M%S") + "_" + provider + ".md")
    # Chats are personal: create the file readable by the owner only (0600).
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write("# Chat with %s (%s)\n\n" % (provider, model))
        for m in history:
            who = "You" if m["role"] == "user" else "AI"
            fh.write("**%s:** %s\n\n" % (who, m["content"]))
    return path


def main(argv=None):
    ap = argparse.ArgumentParser(description="GalaxyHub chat client")
    ap.add_argument("provider", choices=["ollama", "openrouter"])
    ap.add_argument("--model")
    ap.add_argument("--no-memory", action="store_true", help="do not send AI Memory notes")
    ap.add_argument("--once", metavar="PROMPT", help="answer one prompt and exit")
    args = ap.parse_args(argv)

    conf = os.path.join(BASE, "config", "ai.conf")
    model = args.model or read_conf_value(conf, args.provider.upper() + "_MODEL") \
        or DEFAULT_MODELS[args.provider]
    ask = ask_ollama if args.provider == "ollama" else ask_openrouter
    use_memory = not args.no_memory
    history = []

    def turn(text):
        history.append({"role": "user", "content": text})
        try:
            answer = ask(model, build_messages(history, use_memory))
        except KeyboardInterrupt:  # Ctrl+C while waiting: drop the question, keep the chat
            history.pop()
            print("\n[cancelled]\n", file=sys.stderr)
            return None
        except Exception as exc:  # noqa: BLE001 - show any failure as a message, keep chat alive
            history.pop()
            print("\n[error] " + explain_error(exc, args.provider) + "\n", file=sys.stderr)
            return None
        if not answer:
            history.pop()
            print("\n[error] The model returned an empty answer.\n", file=sys.stderr)
            return None
        history.append({"role": "assistant", "content": answer})
        return answer

    if args.once is not None:
        answer = turn(args.once)
        if answer is None:
            return 1
        print(answer)
        return 0

    print("Chatting with %s (%s). Memory: %s" % (args.provider, model, "on" if use_memory else "off"))
    print("Commands: /quit  /clear  /memory  /model NAME\n")
    while True:
        try:
            text = input("you> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not text:
            continue
        if text in ("/quit", "/exit", "/q"):
            break
        if text == "/clear":
            history.clear()
            print("History cleared.\n")
            continue
        if text == "/memory":
            use_memory = not use_memory
            print("Memory is now %s.\n" % ("on" if use_memory else "off"))
            continue
        if text.startswith("/model"):
            parts = text.split(None, 1)
            if len(parts) == 2:
                model = parts[1].strip()
            print("Model: %s\n" % model)
            continue
        answer = turn(text)
        if answer is not None:
            print("\nai> %s\n" % answer)

    path = save_transcript(args.provider, model, history)
    if path:
        print("Saved transcript: " + path)
    return 0


if __name__ == "__main__":
    sys.exit(main())

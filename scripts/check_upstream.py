"""Report new text model IDs and changed prompting and integration guides since the committed snapshot.

Standard library only. Changelogs are not watched: providers post several unrelated entries a week.

python3 scripts/check_upstream.py           exit 0 unchanged, 1 changed, 2 check failed
python3 scripts/check_upstream.py --update  rewrite the snapshot after review
"""

import hashlib
import json
import re
import sys
import urllib.request
from pathlib import Path

SNAPSHOT = Path(__file__).with_name("upstream-snapshot.json")
OPENAI = "https://developers.openai.com/api/docs"
ANTHROPIC = "https://platform.claude.com/docs/en"
PROMPTING = f"{ANTHROPIC}/build-with-claude/prompt-engineering"
TYPESAFE = "https://docs.typesafe.ai"
GOOGLE = "https://ai.google.dev/gemini-api/docs"

MODELS = {
    "openai": (f"{OPENAI}/models/all.md", r"/models/(gpt-\d[a-z0-9.-]*?)\.md"),
    "anthropic": (f"{ANTHROPIC}/models/overview.md", r"\b(claude-[a-z]+-\d[a-z0-9-]*)\b"),
    "google": (f"{GOOGLE}/models.md.txt", r"`(gemini-\d[a-z0-9.-]*)`"),
    "typesafe": (f"{TYPESAFE}/models.md", r"\b(jev-(?:latest|preview|\d+\.\d+\.\d+))\b"),
}
PAGES = [
    f"{OPENAI}/guides/latest-model.md",
    f"{OPENAI}/guides/latest-model/gpt-6-astra.md",
    f"{OPENAI}/guides/prompt-engineering.md",
    f"{PROMPTING}/claude-prompting-best-practices.md",
    f"{PROMPTING}/prompting-claude-fable-5-2.md",
    f"{PROMPTING}/prompting-claude-opus-5-5.md",
    f"{PROMPTING}/prompting-claude-sonnet-5-5.md",
    f"{PROMPTING}/prompting-claude-haiku-5-5.md",
    f"{ANTHROPIC}/build-with-claude/effort.md",
    f"{ANTHROPIC}/build-with-claude/effort-per-message.md",
    f"{ANTHROPIC}/build-with-claude/preserved-thinking.md",
    f"{GOOGLE}/prompting-strategies.md.txt",
    f"{GOOGLE}/whats-new-gemini-4-carbon.md.txt",
    f"{GOOGLE}/whats-new-gemini-4-argon.md.txt",
    f"{GOOGLE}/whats-new-gemini-4-neon.md.txt",
    f"{GOOGLE}/whats-new-gemini-4-hydrogen.md.txt",
    f"{GOOGLE}/thinking.md.txt",
    f"{TYPESAFE}/api.md",
    f"{TYPESAFE}/primitives.md",
    f"{TYPESAFE}/images.md",
]


def fingerprint(text):
    return hashlib.sha256(" ".join(text.split()).encode()).hexdigest()


def diff(old, new):
    changes = []
    for name, ids in new["models"].items():
        before = set(old.get("models", {}).get(name, []))
        changes += [f"New {name} model ID: {i}" for i in sorted(set(ids) - before)]
        changes += [f"Removed {name} model ID: {i}" for i in sorted(before - set(ids))]
    for url, value in new["pages"].items():
        if value != old.get("pages", {}).get(url):
            changes.append(f"Page changed: {url}")
    return changes


def fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": "promptify-upstream-check"})
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read().decode()


def collect():
    return {
        "models": {n: sorted(set(re.findall(p, fetch(u)))) for n, (u, p) in MODELS.items()},
        "pages": {u: fingerprint(fetch(u)) for u in PAGES},
    }


def check():
    current = collect()
    empty = [n for n, v in current["models"].items() if not v]
    if empty:
        print(f"Extraction found nothing for: {', '.join(empty)}. The page format may have changed.")
        return 2
    if "--update" in sys.argv:
        SNAPSHOT.write_text(json.dumps(current, indent=2) + "\n")
        print(f"Updated {SNAPSHOT.name}")
        return 0
    changes = diff(json.loads(SNAPSHOT.read_text()), current)
    if not changes:
        print("No upstream changes since the snapshot.")
        return 0
    print("Upstream docs changed. Follow the Source review steps in MAINTAINING.md.\n")
    print("\n".join(f"- {change}" for change in changes))
    return 1


def main():
    # An uncaught error would exit 1, which the workflow reads as "changed".
    try:
        return check()
    except Exception as error:
        print(f"Upstream check failed: {error!r}")
        return 2


if __name__ == "__main__":
    sys.exit(main())

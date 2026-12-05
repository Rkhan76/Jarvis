"""Qwen3 thinking on/off benchmark against local Ollama.

Run:  uv run python scripts/bench_think.py
"""

import json
import sys
import time
import urllib.request

URL = "http://localhost:11434/api/chat"
MODEL = "qwen3:4b-instruct-2507-q4_K_M"
PROMPT = "Namaste, apna parichay do. 2 line mein."


def ask(label: str, prompt: str, **extra) -> None:
    print(f"\n>>> Running {label} ...", flush=True)
    body = {
        "model": MODEL,
        "stream": False,
        "messages": [{"role": "user", "content": prompt}],
        **extra,
    }
    req = urllib.request.Request(
        URL,
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"},
    )
    t0 = time.time()
    try:
        r = json.load(urllib.request.urlopen(req, timeout=280))
    except Exception as e:  # noqa: BLE001
        print(f"FAILED after {time.time() - t0:.1f}s: {e!r}", flush=True)
        return
    wall = time.time() - t0
    toks = r.get("eval_count", 0)
    tps = toks / (r["eval_duration"] / 1e9) if r.get("eval_duration") else 0
    print(f"=== {label} ===")
    print(f"total time : {wall:.1f}s")
    print(f"model load : {r.get('load_duration', 0) / 1e9:.1f}s")
    print(f"tokens out : {toks}  ({tps:.1f} tok/s)")
    print(f"thinking   : {len(r['message'].get('thinking') or '')} chars")
    print(f"reply      : {r['message']['content'][:300]}", flush=True)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    ask("A: plain (no think param)", PROMPT)
    ask(
        "B: Hinglish command",
        "Mujhe VLC mein Inception movie chalani hai. Ek line mein batao tum kaunsa tool use karoge.",
    )
    print("\nDONE", flush=True)

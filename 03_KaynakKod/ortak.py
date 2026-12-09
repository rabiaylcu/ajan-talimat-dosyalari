"""Ortak yardımcılar: GitHub API istemcisi, yollar, talimat dosyası tanımları."""
import json
import os
import ssl
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path

try:
    import certifi
    _SSL = ssl.create_default_context(cafile=certifi.where())
except ImportError:
    _SSL = ssl.create_default_context()

KOK = Path(__file__).resolve().parent
VERI = KOK / "veri"
SONUC = KOK / "sonuclar"
GORSEL = KOK.parent / "04_Gorseller"
for d in (VERI, SONUC, GORSEL):
    d.mkdir(parents=True, exist_ok=True)

_TOKEN = os.environ.get("GITHUB_TOKEN") or subprocess.run(
    ["gh", "auth", "token"], capture_output=True, text=True).stdout.strip()

# Kök dizindeki talimat dosyası biçimleri (karşılaştırma birimi)
BICIMLER = {
    "CLAUDE.md": "Claude Code",
    "AGENTS.md": "AGENTS.md (Codex vb.)",
    "GEMINI.md": "Gemini CLI",
    ".github/copilot-instructions.md": "GitHub Copilot",
    ".cursorrules": "Cursor (eski)",
    ".windsurfrules": "Windsurf",
}
# Dizin tabanlı biçimler (yalnızca varlık sayılır)
DIZIN_BICIMLERI = {
    ".cursor/rules/": "Cursor kuralları (.mdc)",
    ".github/instructions/": "Copilot yol-özel talimatlar",
    ".claude/": "Claude Code ayar dizini",
}


def api(yol, deneme=5, ham=False):
    """GitHub REST çağrısı; hız sınırına takılınca bekler."""
    url = yol if yol.startswith("http") else "https://api.github.com" + yol
    for i in range(deneme):
        istek = urllib.request.Request(url, headers={
            "Authorization": f"Bearer {_TOKEN}",
            "Accept": "application/vnd.github+json",
            "User-Agent": "yzp-arastirma",
        })
        try:
            with urllib.request.urlopen(istek, timeout=60, context=_SSL) as y:
                veri = y.read()
                return veri if ham else json.loads(veri)
        except urllib.error.HTTPError as e:
            if e.code in (403, 429):
                sifirla = int(e.headers.get("X-RateLimit-Reset", time.time() + 60))
                bekle = max(5, min(sifirla - time.time() + 2, 900))
                if e.headers.get("Retry-After"):
                    bekle = int(e.headers["Retry-After"]) + 1
                print(f"  hız sınırı, {bekle:.0f} sn bekleniyor", flush=True)
                time.sleep(bekle)
                continue
            if e.code in (404, 409, 422, 451):
                return None
            time.sleep(2 ** i)
        except Exception:
            time.sleep(2 ** i)
    return None


def ham_dosya(sahip_depo, ref, yol):
    """raw.githubusercontent üzerinden dosya içeriği (API kotası harcamaz)."""
    url = f"https://raw.githubusercontent.com/{sahip_depo}/{ref}/{urllib.request.quote(yol)}"
    for i in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "yzp-arastirma"}), timeout=60, context=_SSL) as y:
                return y.read().decode("utf-8", errors="replace")
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            time.sleep(2 ** i)
        except Exception:
            time.sleep(2 ** i)
    return None


def jsonl_yaz(yol, kayitlar):
    with open(yol, "w", encoding="utf-8") as f:
        for k in kayitlar:
            f.write(json.dumps(k, ensure_ascii=False) + "\n")


def jsonl_oku(yol):
    with open(yol, encoding="utf-8") as f:
        return [json.loads(s) for s in f if s.strip()]

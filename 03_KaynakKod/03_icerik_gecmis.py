"""Adım 3: Kökteki talimat dosyalarının güncel içeriği, ilk sürümü ve commit geçmişi.

Her (depo, dosya) çifti için:
  - güncel içerik (varsayılan dal) ve ilk commit'teki içerik
  - commit sayısı, ilk/son commit tarihi, farklı yazar sayısı
  - commit mesajında yapay zekâ ortak-yazarlığı izi (ör. "Co-Authored-By: Claude")
Ayrıca bayat komut analizi için kökteki package.json ve Makefile içerikleri.

Çıktılar: veri/dosyalar.jsonl, veri/icerik/<depo>__<dosya>__{guncel,ilk}.txt, veri/derleme/...
"""
import gzip
import re
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from ortak import VERI, api, ham_dosya, jsonl_oku, jsonl_yaz

ICERIK = VERI / "icerik"
DERLEME = VERI / "derleme"
ICERIK.mkdir(exist_ok=True)
DERLEME.mkdir(exist_ok=True)
YZ_IZI = re.compile(r"co-authored-by:\s*(claude|copilot|cursor|codex|gemini|devin|openhands|aider)|"
                    r"generated with \[?claude code|🤖 generated", re.I)
BOT = re.compile(r"\[bot\]$|^(dependabot|renovate|github-actions)", re.I)

depolar = {d["depo"]: d for d in jsonl_oku(VERI / "depolar.jsonl")}
ozet = [s for s in jsonl_oku(VERI / "agac_ozet.jsonl") if s.get("kok")]


def guvenli(ad):
    return ad.replace("/", "__")


def gecmis(depo, dal, yol):
    commitler = []
    for s in range(1, 6):  # en çok 500 commit
        y = api(f"/repos/{depo}/commits?sha={urllib.parse.quote(dal)}&path={urllib.parse.quote(yol)}"
                f"&per_page=100&page={s}")
        if not y:
            break
        commitler += y
        if len(y) < 100:
            break
    return commitler


def isle(s):
    depo = s["depo"]
    dal = depolar[depo]["varsayilan_dal"]
    kayitlar = []
    for yol, bilgi in s["kok"].items():
        k = {"depo": depo, "dosya": yol, "sembolik": bilgi["sembolik"], "boyut": bilgi["boyut"],
             "sha": bilgi["sha"]}
        guncel = ham_dosya(depo, dal, yol)
        k["icerik_var"] = guncel is not None
        if guncel is not None:
            (ICERIK / f"{guvenli(depo)}__{guvenli(yol)}__guncel.txt").write_text(guncel, encoding="utf-8")
        c = gecmis(depo, dal, yol)
        k["commit_sayisi"] = len(c)
        if c:
            tarihler = [x["commit"]["committer"]["date"] for x in c]
            yazarlar = {(x.get("author") or {}).get("login") or x["commit"]["author"]["name"] for x in c}
            k["ilk_commit"] = min(tarihler)
            k["son_commit"] = max(tarihler)
            k["yazar_sayisi"] = len({a for a in yazarlar if a and not BOT.search(a)})
            k["yz_izli_commit"] = sum(1 for x in c if YZ_IZI.search(x["commit"]["message"] or ""))
            k["mesajlar"] = [x["commit"]["message"].split("\n")[0][:200] for x in c][:50]
            ilk_sha = c[-1]["sha"]
            k["ilk_yz_izli"] = bool(YZ_IZI.search(c[-1]["commit"]["message"] or ""))
            if len(c) > 1 and not bilgi["sembolik"]:
                ilk = ham_dosya(depo, ilk_sha, yol)
                if ilk is not None:
                    (ICERIK / f"{guvenli(depo)}__{guvenli(yol)}__ilk.txt").write_text(ilk, encoding="utf-8")
                    k["ilk_icerik_var"] = True
        kayitlar.append(k)
    # derleme dosyaları (bayat komut kontrolü için)
    agac = VERI / "agaclar" / f"{guvenli(depo)}.txt.gz"
    if agac.exists():
        with gzip.open(agac, "rt", encoding="utf-8") as f:
            kok_dosyalar = {sat.split("\t", 1)[1].strip() for sat in f}
        for ad in ("package.json", "Makefile", "justfile", "pyproject.toml"):
            if ad in kok_dosyalar:
                ic = ham_dosya(depo, dal, ad)
                if ic:
                    (DERLEME / f"{guvenli(depo)}__{ad}").write_text(ic, encoding="utf-8")
    return kayitlar


tum = []
with ThreadPoolExecutor(6) as h:
    for i, r in enumerate(h.map(isle, ozet), 1):
        tum += r
        if i % 50 == 0:
            print(i, "/", len(ozet), "depo", flush=True)
jsonl_yaz(VERI / "dosyalar.jsonl", tum)
print("Bitti:", len(tum), "dosya")

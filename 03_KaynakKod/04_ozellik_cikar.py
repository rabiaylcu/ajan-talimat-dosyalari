"""Adım 4: Dosya başına özellik çıkarımı.

  - boyut (satır, kelime, başlık), vurgu yoğunluğu (MUST/NEVER/IMPORTANT ...)
  - köken: araç şablonu (/init) imzası — ilk sürümde ve güncel sürümde
  - içerik kategorileri (sözlük tabanlı sınıflandırıcı, 10 kategori; elle denetimde güvenilmez bulunan "Dokümantasyon" çıkarıldı)
  - yönlendirme dosyası mı (ör. "See AGENTS.md"), sembolik bağ mı
  - bayat referanslar: depoda olmayan yollar, package.json'da olmayan npm betikleri,
    Makefile'da olmayan make hedefleri
Çıktılar: sonuclar/ozellikler.csv, sonuclar/bayat_referanslar.csv
"""
import difflib
import gzip
import json
import re
import pandas as pd
from ortak import SONUC, VERI, jsonl_oku

ICERIK = VERI / "icerik"
DERLEME = VERI / "derleme"
g = lambda ad: ad.replace("/", "__")

# ---------------- köken imzaları ----------------
IMZALAR = {
    # Claude Code /init çıktısının sabit açılış cümlesi
    "claude_init": re.compile(r"This file provides guidance to Claude Code \(claude\.ai/code\)", re.I),
    # Codex CLI /init: "# Repository Guidelines" + standart alt başlıklar
    "codex_init": None,
    # Gemini CLI /init: "This file ... instructional context ... Gemini"
    "gemini_init": re.compile(r"instructional context for future interactions|"
                              r"provides (?:context|guidance) (?:for|to) Gemini", re.I),
}
# Codex şablonunun beş standart bölümü; sürümler arası başlık varyantlarına karşı esnek anahtarlar
CODEX_ANAHTAR = [r"project structure", r"build, test", r"coding style", r"testing", r"commit"]


def koken(metin):
    if not metin:
        return "yok"
    if IMZALAR["claude_init"].search(metin[:600]):
        return "claude_init"
    alt = metin.lower()
    if alt.lstrip().startswith("# repository guidelines"):
        basliklar = [s for s in alt.splitlines() if s.startswith("## ")]
        if sum(any(re.search(k, b) for b in basliklar) for k in CODEX_ANAHTAR) >= 3:
            return "codex_init"
    if IMZALAR["gemini_init"].search(metin[:800]):
        return "gemini_init"
    return "insan"


# ---------------- içerik kategorileri ----------------
KATEGORILER = {
    "Genel bakış": r"overview|about (this|the) project|introduction|project description|what (this|it) is",
    "Derleme/çalıştırma": r"\b(build|install(ation)?|setup|getting started|running|run locally|commands?|development workflow|dev server)\b",
    "Test": r"\b(tests?|testing|pytest|jest|vitest|unit tests?|e2e|coverage)\b",
    "Mimari/yapı": r"\b(architecture|project structure|directory|folder|layout|modules?|components?|codebase structure)\b",
    "Kod stili": r"\b(code style|coding style|conventions?|naming|formatting|lint(ing|er)?|prettier|eslint|ruff|black|clippy|gofmt)\b",
    "Git/PR süreci": r"\b(commit messages?|pull requests?|\bPRs?\b|branch(es|ing)?|changelog|code review)\b",
    "Güvenlik": r"\b(security|secrets?|credentials?|api keys?|vulnerab\w*|sanitiz\w*|injection)\b",
    "Performans": r"\b(performance|optimi[sz]\w*|latency|memory usage|benchmarks?|profil\w*)\b",
    "Hata ayıklama": r"\b(debug\w*|troubleshoot\w*|logging|error handling)\b",
    "Bağımlılık/ortam": r"\b(dependenc(y|ies)|environment variables?|\.env|python version|node version|toolchain|docker)\b",
}
KAT_RE = {k: re.compile(v, re.I) for k, v in KATEGORILER.items()}


def kategoriler(metin):
    basliklar = "\n".join(s for s in metin.splitlines() if s.lstrip().startswith("#"))
    sonuc = {}
    for k, r in KAT_RE.items():
        sonuc[k] = int(bool(r.search(basliklar)) or len(r.findall(metin)) >= 3)
    return sonuc


VURGU = re.compile(r"\b(MUST(?: NOT)?|NEVER|ALWAYS|IMPORTANT|CRITICAL|DO NOT|DON'T|REQUIRED|SHOULD NOT)\b")
YONLENDIRME = re.compile(r"(see|read|refer to|follow|@)\s*\[?`?(\./)?(AGENTS|CLAUDE|GEMINI|README|CONTRIBUTING)\.md", re.I)

# ---------------- bayat referans tespiti ----------------
SATIRICI_KOD = re.compile(r"`([^`\n]{2,200})`")
MD_LINK = re.compile(r"\]\((?!https?:|mailto:|#)([^)\s]+)\)")
UZANTI = re.compile(r"\.(py|ts|tsx|js|jsx|mjs|cjs|json|ya?ml|toml|md|go|rs|java|kt|kts|cs|cpp|cc|h|hpp|c|php|rb|sh|sql|proto|gradle|xml|cfg|ini|lock|mdc|vue|svelte|scss|css|html)$", re.I)
YOK_SAY = re.compile(r"(^|/)(node_modules|dist|build|target|out|coverage|\.venv|venv|__pycache__|\.next|tmp|\.cache|\.git|\.env[^/]*|vendor|bin|obj|\.idea|\.vscode)(/|$)|"
                     r"path/to|your[-_]|example|foo|bar\b|xxx|<|>|\{|\}|\*|\$|\.\.\.|^~|^/|^-|=|\s|:|^\.\./|\|", re.I)


GIT_DAL = {"origin", "upstream", "feat", "feature", "fix", "bugfix", "hotfix", "chore", "release",
           "refactor", "docs", "semver", "main", "master", "dev", "develop", "refs", "heads", "users", "user"}
ALAN_ADI = re.compile(r"^[\w\-]+(\.[\w\-]+)*\.(io|com|org|net|dev|ai|co|app|cloud|gov|edu)$", re.I)


YER_TUTUCU = re.compile(r"(^|/)(new|my)[a-z_\-]*(/|\.|$)|XX|ISSUE_NUMBER|NUMBER|placeholder|sample|template|YYYY|VERSION|X\.Y|\.local\.|(^|/)[A-Za-z](/|$)|(^|/)\d+(/|$)", re.I)
URETILEN = {"output", "outputs", "generated", "gen", "reports", "results", "logs", "artifacts", "release", "releases-out"}


def yol_adaylari(metin, dizin_adlari, sahip_depo=()):
    """Depoya 'demirlenmiş' yol referansları: '/' içeren, ilk bileşeni depoda gerçekten var olan
    bir dizin adı olan yollar. Paket adları (@scope/x), git dalları (origin/dev, feat/x),
    alan adları, yer tutucular (ORG/NAME) ve modül yolları bu ölçütle elenir."""
    adaylar = set()
    for m in SATIRICI_KOD.findall(metin) + MD_LINK.findall(metin):
        a = m.strip().strip("'\"").split("#")[0]
        a = re.sub(r"^\./", "", a).rstrip("/.,;:)")
        if not a or len(a) < 3 or "/" not in a or "@" in a or YOK_SAY.search(a) or a.startswith("http"):
            continue
        if not re.fullmatch(r"[\w.\-/+]+", a):
            continue
        parca = a.split("/")
        if parca[0].lower() in GIT_DAL or ALAN_ADI.match(parca[0]) or all(p.isupper() for p in parca if p):
            continue
        if YER_TUTUCU.search(a) or (len(parca) == 2 and not UZANTI.search(a)
                                    and (parca[0].lower() == parca[1].lower() or parca[0].lower() in sahip_depo)):
            continue  # örnek/yer tutucu adlar, sahip/depo atıfları (ör. dotnet/runtime)
        if any(p.lower() in URETILEN for p in parca):
            continue  # derleme/test çıktısı dizinleri
        if parca[0] not in dizin_adlari:
            continue
        adaylar.add(a)
    return adaylar


def agac_yukle(depo):
    yol = VERI / "agaclar" / f"{g(depo)}.txt.gz"
    if not yol.exists():
        return None
    yollar, dizinler, altmodul = [], set(), []
    with gzip.open(yol, "rt", encoding="utf-8") as f:
        for s in f:
            if "\t" not in s:
                continue
            tur, p = s.rstrip("\n").split("\t", 1)
            yollar.append(p)
            if tur in ("t", "c"):
                dizinler.add(p.rsplit("/", 1)[-1])
            if tur == "c":  # git alt modülü: içeriği ağaçta yok
                altmodul.append(p)
    return yollar, dizinler, altmodul


def ek_kumesi(yollar):
    """Her yolun tüm bileşen-alt dizilerini (ör. a/b/c -> a/b, b/c, b, ...) içeren küme.
    Referans, ağaçtaki herhangi bir yolun ardışık bileşenleriyle eşleşirse 'var' sayılır
    (göreli yollar ve alt dizin bağlamı için hoşgörülü, yani temkinli ölçüm)."""
    s = set()
    for p in yollar:
        parca = p.split("/")
        n = len(parca)
        for i in range(n):
            for j in range(i + 1, min(n, i + 6) + 1):
                s.add("/".join(parca[i:j]))
                if "." in parca[j - 1]:  # uzantısız atıf (ör. metric/BasicMetrics -> .java)
                    s.add("/".join(parca[i:j - 1] + [parca[j - 1].split(".")[0]]))
    return s


def var_mi(ref, ekler):
    return ref in ekler


def benzerlik(a, b):
    """İlk ve güncel sürüm benzerliği (satır düzeyinde, hızlı)."""
    sm = difflib.SequenceMatcher(None, a.splitlines(), b.splitlines(), autojunk=False)
    return sm.ratio()


KOD_BLOK = re.compile(r"```[^\n]*\n(.*?)```", re.S)
KESIK = {s["depo"] for s in jsonl_oku(VERI / "agac_ozet.jsonl") if s.get("kesik")}
NPM = re.compile(r"\b(?:npm|pnpm|yarn|bun) run ([\w:\-.]+)")
MAKE = re.compile(r"(?<![\w-])make ([\w\-.]+)")


def npm_betikleri(depo, yollar):
    pj = [p for p in yollar if p.endswith("package.json") and "node_modules" not in p]
    if pj != ["package.json"]:
        return None  # monorepo/eksik: kontrol dışı (temkinli)
    dosya = DERLEME / f"{g(depo)}__package.json"
    try:
        return set(json.loads(dosya.read_text(encoding="utf-8")).get("scripts", {}))
    except Exception:
        return None


def make_hedefleri(depo, yollar):
    mk = [p for p in yollar if p.rsplit("/", 1)[-1] in ("Makefile", "makefile", "GNUmakefile")]
    if mk != ["Makefile"]:
        return None
    dosya = DERLEME / f"{g(depo)}__Makefile"
    if not dosya.exists():
        return None
    ic = dosya.read_text(encoding="utf-8", errors="replace")
    if re.search(r"^\s*-?include\s", ic, re.M) or "%:" in ic:
        return None
    return set(re.findall(r"^([\w\-.]+)\s*:(?!=)", ic, re.M))


# ---------------- ana döngü ----------------
depolar = {d["depo"]: d for d in jsonl_oku(VERI / "depolar.jsonl")}
dosyalar = jsonl_oku(VERI / "dosyalar.jsonl")
satirlar, bayatlar = [], []
agac_onbellek = {}

for k in dosyalar:
    depo, ad = k["depo"], k["dosya"]
    yol_g = ICERIK / f"{g(depo)}__{g(ad)}__guncel.txt"
    metin = yol_g.read_text(encoding="utf-8") if yol_g.exists() else ""
    yol_i = ICERIK / f"{g(depo)}__{g(ad)}__ilk.txt"
    ilk = yol_i.read_text(encoding="utf-8") if yol_i.exists() else (metin if k.get("commit_sayisi") == 1 else None)
    sat = metin.splitlines()
    d = depolar[depo]
    r = {
        "depo": depo, "dosya": ad, "dil": d["dil"], "yildiz": d["yildiz"],
        "depo_yasi_gun": (pd.Timestamp("2026-11-30", tz="UTC") - pd.Timestamp(d["olusturma"])).days,
        "sembolik": k["sembolik"], "satir": len(sat), "kelime": len(metin.split()),
        "baslik": sum(1 for s in sat if s.lstrip().startswith("#")),
        "vurgu": len(VURGU.findall(metin)),
        "yonlendirme": bool(len(sat) <= 15 and YONLENDIRME.search(metin)),
        "commit_sayisi": k.get("commit_sayisi", 0), "yazar_sayisi": k.get("yazar_sayisi", 0),
        "yz_izli_commit": k.get("yz_izli_commit", 0), "ilk_yz_izli": k.get("ilk_yz_izli", False),
        "ilk_commit": k.get("ilk_commit"), "son_commit": k.get("son_commit"),
        "koken_guncel": koken(metin) if not k["sembolik"] else "sembolik",
        "koken_ilk": koken(ilk) if (ilk and not k["sembolik"]) else ("sembolik" if k["sembolik"] else "bilinmiyor"),
        "ilk_satir": len(ilk.splitlines()) if ilk else None,
        "benzerlik_ilk_guncel": benzerlik(ilk, metin) if ilk and metin else None,
        "acilis": (sat[0][:120] if sat else ""),
        "acilis2": " ".join(s.strip() for s in sat[:4] if s.strip())[:200],
    }
    if not k["sembolik"] and metin:
        r.update({f"kat_{x}": v for x, v in kategoriler(metin).items()})
        # bayatlık
        if depo not in agac_onbellek:
            agac_onbellek.clear()
            yuk = agac_yukle(depo)
            yollar, dizinler, altmodul = yuk if yuk else (None, set(), [])
            if depo in KESIK:
                yollar = None  # kesik ağaç: bayatlık ölçülemez
            agac_onbellek[depo] = (yollar, dizinler, ek_kumesi(yollar or []), altmodul)
        yollar, dizinler, ekler, altmodul = agac_onbellek[depo]
        if yollar:
            refs = yol_adaylari(metin, dizinler, {x.lower() for x in depo.split("/")})
            refs = {x for x in refs if not any(x == a or x.startswith(a + "/") or ("/" + a.rsplit("/", 1)[-1] + "/") in ("/" + x + "/") for a in altmodul)}
            olmayan = sorted(x for x in refs if not var_mi(x, ekler))
            npm = npm_betikleri(depo, yollar)
            kod = "\n".join(SATIRICI_KOD.findall(metin) + KOD_BLOK.findall(metin))
            npm_ref = set(NPM.findall(kod)) if npm is not None else set()
            npm_ref = {x for x in npm_ref if not x.startswith("-") and not x.endswith(":")}
            npm_yok = sorted(x for x in npm_ref if x not in npm)
            mk = make_hedefleri(depo, yollar)
            mk_ref = {x for x in MAKE.findall(kod) if not x.startswith("-")} if mk is not None else set()
            mk_yok = sorted(x for x in mk_ref if x not in mk)
            r.update({"yol_ref": len(refs), "yol_bayat": len(olmayan), "npm_ref": len(npm_ref),
                      "npm_bayat": len(npm_yok), "make_ref": len(mk_ref), "make_bayat": len(mk_yok)})
            for tur, liste in (("yol", olmayan), ("npm", npm_yok), ("make", mk_yok)):
                for x in liste:
                    bayatlar.append({"depo": depo, "dosya": ad, "tur": tur, "referans": x})
    satirlar.append(r)

df = pd.DataFrame(satirlar)
df.to_csv(SONUC / "ozellikler.csv", index=False)
pd.DataFrame(bayatlar).to_csv(SONUC / "bayat_referanslar.csv", index=False)
print(df.shape, "| bayat referans:", len(bayatlar))
print(df["koken_ilk"].value_counts(), df["koken_guncel"].value_counts(), sep="\n")

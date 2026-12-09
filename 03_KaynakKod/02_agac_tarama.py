"""Adım 2: Her deponun dosya ağacını çekip talimat dosyalarını tespit et.

Çıktılar:
  veri/agac_ozet.jsonl   : depo başına bulunan talimat dosyaları (+ sembolik bağlar)
  veri/agaclar/<depo>.txt.gz : talimat dosyası olan depoların tam yol listesi
                               (bayat referans analizi için)
"""
import gzip
from concurrent.futures import ThreadPoolExecutor
from ortak import BICIMLER, DIZIN_BICIMLERI, VERI, api, jsonl_oku, jsonl_yaz

AGAC_DIZ = VERI / "agaclar"
AGAC_DIZ.mkdir(exist_ok=True)
TEMEL_ADLAR = {"claude.md", "agents.md", "gemini.md"}


def tara(d):
    depo, dal = d["depo"], d["varsayilan_dal"]
    agac = api(f"/repos/{depo}/git/trees/{dal}?recursive=1")
    if not agac or "tree" not in agac:
        return {"depo": depo, "hata": True}
    ogeler = agac["tree"]
    yollar = {o["path"]: o for o in ogeler}
    kok = {}
    for yol in BICIMLER:
        if yol in yollar and yollar[yol]["type"] == "blob":
            o = yollar[yol]
            kok[yol] = {"sembolik": o["mode"] == "120000", "boyut": o.get("size"), "sha": o["sha"]}
    dizin = {k: sum(1 for p in yollar if p.startswith(k) and yollar[p]["type"] == "blob")
             for k in DIZIN_BICIMLERI}
    ic_ice = [p for p, o in yollar.items() if o["type"] == "blob" and "/" in p
              and p.rsplit("/", 1)[1].lower() in TEMEL_ADLAR]
    sonuc = {"depo": depo, "hata": False, "kesik": agac.get("truncated", False),
             "dosya_sayisi": sum(1 for o in ogeler if o["type"] == "blob"),
             "kok": kok, "dizin": dizin, "ic_ice_sayisi": len(ic_ice), "ic_ice_ornek": ic_ice[:20]}
    if kok or any(dizin.values()) or ic_ice:
        ad = depo.replace("/", "__")
        with gzip.open(AGAC_DIZ / f"{ad}.txt.gz", "wt", encoding="utf-8") as f:
            for p, o in yollar.items():
                f.write(f"{o['type'][0]}\t{p}\n")
    return sonuc


depolar = jsonl_oku(VERI / "depolar.jsonl")
with ThreadPoolExecutor(8) as h:
    sonuclar = []
    for i, s in enumerate(h.map(tara, depolar), 1):
        sonuclar.append(s)
        if i % 200 == 0:
            print(i, "depo tarandı", flush=True)
jsonl_yaz(VERI / "agac_ozet.jsonl", sonuclar)
print("Bitti. Talimat dosyası olan depo:",
      sum(1 for s in sonuclar if s.get("kok")))

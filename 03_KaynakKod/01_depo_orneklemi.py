"""Adım 1: Popüler ve etkin GitHub depolarından dil katmanlı örneklem.

Ölçüt: >= 1000 yıldız, son 90 gün içinde push, fork/arşiv değil.
Her dil için yıldıza göre ilk 300 depo (GitHub arama API'si sorgu başına
en çok 1000 sonuç döndürür; 3 sayfa x 100).
Çıktı: veri/depolar.jsonl
"""
import time
from ortak import VERI, api, jsonl_yaz

DILLER = ["Python", "TypeScript", "JavaScript", "Go", "Rust",
          "Java", "C++", "C#", "PHP", "Kotlin"]
SINIR_TARIH = "2026-09-01"
SAYFA = 3

kayitlar, gorulen = [], set()
for dil in DILLER:
    q = f"language:\"{dil}\" stars:>=1000 pushed:>={SINIR_TARIH} fork:false archived:false"
    for s in range(1, SAYFA + 1):
        yanit = api(f"/search/repositories?q={__import__('urllib.parse').parse.quote(q)}"
                    f"&sort=stars&order=desc&per_page=100&page={s}")
        if not yanit:
            break
        for d in yanit["items"]:
            if d["full_name"] in gorulen:
                continue
            gorulen.add(d["full_name"])
            kayitlar.append({
                "depo": d["full_name"], "dil": dil, "yildiz": d["stargazers_count"],
                "fork_sayisi": d["forks_count"], "olusturma": d["created_at"],
                "son_push": d["pushed_at"], "varsayilan_dal": d["default_branch"],
                "boyut_kb": d["size"], "konular": d.get("topics", []),
            })
        print(f"{dil} sayfa {s}: toplam {len(kayitlar)}", flush=True)
        time.sleep(2.5)  # arama API'si: 30 istek/dk

jsonl_yaz(VERI / "depolar.jsonl", kayitlar)
print("Bitti:", len(kayitlar), "depo")

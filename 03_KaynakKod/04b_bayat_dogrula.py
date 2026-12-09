"""Adım 4b: Bayat yol referanslarının geçmişe dayalı doğrulanması.

Depoda bulunmayan her yol referansı için GitHub commit geçmişi sorgulanır
(/commits?path=<ref>):
  - geçmişte commit varsa   -> "silinmiş/taşınmış" (gerçek bağlam çürümesi)
  - hiç commit yoksa        -> "hiç var olmamış" (planlanan, hayali ya da hatalı yol)
Dizin atıfları için de çalışır (commits?path=dizin, o dizine dokunan commitleri döndürür).
Çıktı: sonuclar/bayat_referanslar_dogrulanmis.csv
"""
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
import pandas as pd
from ortak import SONUC, VERI, api, jsonl_oku

depolar = {d["depo"]: d for d in jsonl_oku(VERI / "depolar.jsonl")}
b = pd.read_csv(SONUC / "bayat_referanslar.csv")
yol = b[b["tur"] == "yol"].drop_duplicates(["depo", "referans"])


def sorgula(satir):
    depo, ref = satir
    dal = depolar[depo]["varsayilan_dal"]
    y = api(f"/repos/{depo}/commits?sha={urllib.parse.quote(dal)}&path={urllib.parse.quote(ref)}&per_page=1")
    if y is None:
        return "bilinmiyor", None
    if len(y) == 0:
        return "hic_var_olmamis", None
    return "silinmis_tasinmis", y[0]["commit"]["committer"]["date"]


with ThreadPoolExecutor(6) as h:
    sonuc = list(h.map(sorgula, zip(yol["depo"], yol["referans"])))
yol = yol.assign(gecmis=[s[0] for s in sonuc], son_iz=[s[1] for s in sonuc])
b = b.merge(yol[["depo", "referans", "gecmis", "son_iz"]], on=["depo", "referans"], how="left")
b.loc[b["tur"] != "yol", "gecmis"] = "komut"
b.to_csv(SONUC / "bayat_referanslar_dogrulanmis.csv", index=False)
print(b["gecmis"].value_counts())

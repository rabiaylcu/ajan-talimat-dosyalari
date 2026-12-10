"""Adım 5: İstatistiksel analiz, tablolar ve şekiller (AS1–AS3).

Çıktılar: sonuclar/analiz_ozeti.json, sonuclar/tablo*.csv/.md, 04_Gorseller/Sekil*.png
"""
import json
import locale
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import statsmodels.api as sm
from scipy import stats
from statsmodels.stats.proportion import proportion_confint
from ortak import BICIMLER, GORSEL, SONUC, VERI, jsonl_oku

# Doğrulanmış kategorik palet (dataviz referans paleti, açık tema)
RENK = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
GRI, METIN, IKINCIL = "#d9d9d9", "#191919", "#666666"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": "#999999",
                     "axes.labelcolor": METIN, "xtick.color": IKINCIL, "ytick.color": IKINCIL,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
                     "grid.color": "#ececec", "grid.linewidth": 0.6, "axes.axisbelow": True,
                     "savefig.dpi": 220, "savefig.bbox": "tight"})
# Eksenlerde ve etiketlerde Türkçe ondalık virgülü
locale.setlocale(locale.LC_NUMERIC, "tr_TR.UTF-8")
plt.rcParams["axes.formatter.use_locale"] = True
virgul = lambda x: str(x).replace(".", ",")
KISA = {"CLAUDE.md": "CLAUDE.md", "AGENTS.md": "AGENTS.md", "GEMINI.md": "GEMINI.md",
        ".github/copilot-instructions.md": "copilot-instr.", ".cursorrules": ".cursorrules",
        ".windsurfrules": ".windsurfrules"}
OZ = {}


def wilson(k, n):
    lo, hi = proportion_confint(k, n, method="wilson") if n else (np.nan, np.nan)
    return round(100 * k / n, 1) if n else np.nan, round(100 * lo, 1), round(100 * hi, 1)


def cliff(a, b):
    a, b = np.asarray(a), np.asarray(b)
    if not len(a) or not len(b):
        return np.nan
    gt = sum((x > b).sum() for x in a); lt = sum((x < b).sum() for x in a)
    return (gt - lt) / (len(a) * len(b))


def md_tablo(df, ad):
    df.to_csv(SONUC / f"{ad}.csv", index=False)
    (SONUC / f"{ad}.md").write_text(df.to_markdown(index=False), encoding="utf-8")


# ======================= AS1: Benimseme =======================
depolar = pd.DataFrame(jsonl_oku(VERI / "depolar.jsonl"))
agac = pd.DataFrame(jsonl_oku(VERI / "agac_ozet.jsonl"))
agac = agac[~agac["hata"]].merge(depolar[["depo", "dil", "yildiz"]], on="depo")
N = len(agac)
for b in BICIMLER:
    agac[b] = agac["kok"].apply(lambda k: isinstance(k, dict) and b in k)
agac["herhangi"] = agac[list(BICIMLER)].any(axis=1)
agac["bicim_sayisi"] = agac[list(BICIMLER)].sum(axis=1)
agac["cursor_dizin"] = agac["dizin"].apply(lambda d: (d or {}).get(".cursor/rules/", 0) > 0)
agac["claude_dizin"] = agac["dizin"].apply(lambda d: (d or {}).get(".claude/", 0) > 0)
agac["herhangi_genis"] = agac["herhangi"] | agac["cursor_dizin"] | agac["ic_ice_sayisi"].gt(0)

OZ["orneklem"] = {"depo": int(len(depolar)), "taranan": N, "kesik_agac": int(agac["kesik"].sum()),
                  "yildiz_medyan": float(depolar["yildiz"].median())}
OZ["benimseme"] = {"herhangi_kok": wilson(agac["herhangi"].sum(), N),
                   "herhangi_genis": wilson(agac["herhangi_genis"].sum(), N),
                   "cursor_rules_dizin": wilson(agac["cursor_dizin"].sum(), N),
                   "claude_dizin": wilson(agac["claude_dizin"].sum(), N),
                   "ic_ice": wilson(agac["ic_ice_sayisi"].gt(0).sum(), N)}
t1 = []
for b in BICIMLER:
    p, lo, hi = wilson(agac[b].sum(), N)
    t1.append({"Biçim": b, "Depo": int(agac[b].sum()), "Oran (%)": p, "%95 GA": f"[{lo}, {hi}]"})
md_tablo(pd.DataFrame(t1), "tablo1_bicim_benimseme")

# dil bazında
dil = agac.groupby("dil").agg(n=("depo", "size"), herhangi=("herhangi", "sum"),
                              **{KISA[b]: (b, "sum") for b in BICIMLER}).reset_index()
dil["oran"] = 100 * dil["herhangi"] / dil["n"]
chi = stats.chi2_contingency(pd.crosstab(agac["dil"], agac["herhangi"]))
OZ["dil_ki_kare"] = {"chi2": round(chi[0], 2), "df": int(chi[2]), "p": float(chi[1]),
                     "cramers_v": round(float(np.sqrt(chi[0] / (N * 1))), 3)}
dil.sort_values("oran", ascending=False).round(1).to_csv(SONUC / "tablo2_dil_benimseme.csv", index=False)
# yıldız ile ilişki
OZ["yildiz_mwu"] = {"medyan_var": float(agac.loc[agac.herhangi, "yildiz"].median()),
                    "medyan_yok": float(agac.loc[~agac.herhangi, "yildiz"].median()),
                    "p": float(stats.mannwhitneyu(agac.loc[agac.herhangi, "yildiz"], agac.loc[~agac.herhangi, "yildiz"]).pvalue)}

# Şekil 2: dil bazında benimseme (yatay çubuk, biçim yığını yerine "herhangi" + CI)
d2 = dil.sort_values("oran")
ci = [wilson(h, n) for h, n in zip(d2["herhangi"], d2["n"])]
fig, ax = plt.subplots(figsize=(6.2, 3.4))
ax.barh(d2["dil"], d2["oran"], color=RENK[0], height=0.62)
ax.errorbar(d2["oran"], d2["dil"], xerr=[[p - lo for p, lo, _ in ci], [hi - p for p, _, hi in ci]],
            fmt="none", ecolor=IKINCIL, elinewidth=0.9, capsize=2)
for y, (v, n) in enumerate(zip(d2["oran"], d2["n"])):
    ax.text(ci[y][2] + 1.0, y, f"%{virgul(f'{v:.1f}')}", va="center", fontsize=8, color=METIN)
ax.set_xlabel("Kökte en az bir talimat dosyası olan depoların oranı (%)")
ax.set_xlim(0, max(d2["oran"]) * 1.35); ax.grid(axis="y", visible=False)
fig.savefig(GORSEL / "Sekil3_Dil_Benimseme.png"); plt.close(fig)

# Şekil 3: biçim benimseme + çoklu biçim
fig, axs = plt.subplots(1, 2, figsize=(7.2, 2.9), gridspec_kw={"width_ratios": [1.5, 1]})
t1d = pd.DataFrame(t1).sort_values("Oran (%)")
axs[0].barh([KISA[b] for b in t1d["Biçim"]], t1d["Oran (%)"], color=RENK[0], height=0.6)
for y, v in enumerate(t1d["Oran (%)"]):
    axs[0].text(v + 0.3, y, f"%{virgul(v)}", va="center", fontsize=8)
axs[0].set_xlabel("Depoların oranı (%)"); axs[0].grid(axis="y", visible=False)
axs[0].set_title("(a) Biçimlere göre benimseme", fontsize=9, loc="left")
bs = agac.loc[agac.herhangi, "bicim_sayisi"].clip(upper=4).value_counts().sort_index()
axs[1].bar([str(i) if i < 4 else "4+" for i in bs.index], 100 * bs / bs.sum(), color=RENK[0], width=0.6)
for x, v in enumerate(100 * bs / bs.sum()):
    axs[1].text(x, v + 1, f"%{v:.0f}", ha="center", fontsize=8)
axs[1].set_ylim(0, 66); axs[1].set_xlabel("Depodaki biçim sayısı"); axs[1].set_ylabel("Benimseyen depoların %'si")
axs[1].set_title("(b) Çoklu biçim kullanımı", fontsize=9, loc="left"); axs[1].grid(axis="x", visible=False)
fig.tight_layout(); fig.savefig(GORSEL / "Sekil2_Bicim_Benimseme.png"); plt.close(fig)

# ======================= AS2: Köken ve içerik =======================
f = pd.read_csv(SONUC / "ozellikler.csv")
OZ["dosya"] = {"toplam": int(len(f)), "sembolik": int(f["sembolik"].sum()),
               "yonlendirme": int(f["yonlendirme"].sum())}
# çoklu biçimli depolarda birlikte tutma mekanizması
mek = []
for depo, grup in f.groupby("depo"):
    if len(grup) < 2:
        continue
    icerikler = []
    for _, r in grup.iterrows():
        p = VERI / "icerik" / f"{depo.replace('/', '__')}__{r['dosya'].replace('/', '__')}__guncel.txt"
        icerikler.append(p.read_text(encoding="utf-8").strip() if p.exists() else "")
    gercek = [c for c, s, y in zip(icerikler, grup["sembolik"], grup["yonlendirme"]) if not s and not y]
    if grup["sembolik"].any():
        m = "Sembolik bağ"
    elif grup["yonlendirme"].any():
        m = "Yönlendirme dosyası"
    elif len(set(gercek)) < len(gercek):
        m = "Birebir kopya"
    else:
        m = "Ayrı içerikler"
    mek.append(m)
OZ["coklu_mekanizma"] = pd.Series(mek).value_counts().to_dict()

g = f[(~f["sembolik"]) & (~f["yonlendirme"]) & (f["satir"] > 0)].copy()
g["init_ilk"] = g["koken_ilk"].str.endswith("_init")
g["init_guncel"] = g["koken_guncel"].str.endswith("_init")
bil = g[g["koken_ilk"] != "bilinmiyor"]
OZ["koken"] = {"analiz_dosya": int(len(g)), "ilk_surumu_bilinen": int(len(bil)),
               "init_ile_baslayan": wilson(bil["init_ilk"].sum(), len(bil)),
               "init_guncel": wilson(g["init_guncel"].sum(), len(g)),
               "dagilim_ilk": bil["koken_ilk"].value_counts().to_dict()}
kok_bicim = []
for b in BICIMLER:
    s = bil[bil["dosya"] == b]
    if len(s):
        p, lo, hi = wilson(s["init_ilk"].sum(), len(s))
        kok_bicim.append({"Biçim": b, "n": len(s), "Şablonla başlayan": int(s["init_ilk"].sum()),
                          "Oran (%)": p, "%95 GA": f"[{lo}, {hi}]"})
md_tablo(pd.DataFrame(kok_bicim), "tablo3_koken_bicim")

# şablonla başlayanların evrimi
ib = bil[bil["init_ilk"] & (bil["commit_sayisi"] > 1)]
OZ["init_evrim"] = {
    "n_birden_cok_commit": int(len(ib)),
    "imza_korunan_%": wilson(ib["init_guncel"].sum(), len(ib)),
    "benzerlik_medyan": float(ib["benzerlik_ilk_guncel"].median()) if len(ib) else None,
    "satir_ilk_medyan": float(ib["ilk_satir"].median()) if len(ib) else None,
    "satir_guncel_medyan": float(ib["satir"].median()) if len(ib) else None,
    "hic_degismeyen_tek_commit_%": wilson(int((bil["init_ilk"] & (bil["commit_sayisi"] == 1)).sum()),
                                          int(bil["init_ilk"].sum())),
}
# init vs insan karşılaştırması (güncel boyut, vurgu, commit)
A, B = bil[bil.init_ilk], bil[~bil.init_ilk]
kars = []
for deg, ad in (("satir", "Satır"), ("baslik", "Başlık"), ("vurgu", "Vurgulu direktif"),
                ("commit_sayisi", "Commit"), ("yazar_sayisi", "Yazar")):
    if len(A) and len(B):
        u = stats.mannwhitneyu(A[deg], B[deg])
        kars.append({"Değişken": ad, "Şablon medyan": float(A[deg].median()), "İnsan medyan": float(B[deg].median()),
                     "p (MWU)": float(u.pvalue), "Cliff δ": round(cliff(A[deg], B[deg]), 3)})
md_tablo(pd.DataFrame(kars).round(4), "tablo4_koken_karsilastirma")

# kategoriler
KAT = [c for c in g.columns if c.startswith("kat_")]
kat = pd.DataFrame({"Kategori": [c[4:] for c in KAT],
                    "Tümü (%)": [100 * g[c].mean() for c in KAT],
                    "Şablon (%)": [100 * A[c].mean() if len(A) else np.nan for c in KAT],
                    "İnsan (%)": [100 * B[c].mean() if len(B) else np.nan for c in KAT]})
pv = []
for c in KAT:
    tab = pd.crosstab(bil["init_ilk"], bil[c])
    pv.append(stats.fisher_exact(tab)[1] if tab.shape == (2, 2) else np.nan)
kat["p (Fisher)"] = pv
kat = kat.sort_values("Tümü (%)", ascending=False).round(3)
md_tablo(kat, "tablo5_kategoriler")

# Şekil 4: köken — (a) biçime göre şablon payı (b) ilk→güncel satır
fig, axs = plt.subplots(1, 2, figsize=(7.2, 3.0))
kb = pd.DataFrame(kok_bicim)
kb = kb[kb["n"] >= 10].sort_values("Oran (%)")
axs[0].barh([f"{KISA[b]} (n={n})" for b, n in zip(kb["Biçim"], kb["n"])], kb["Oran (%)"], color=RENK[1], height=0.55)
for y, v in enumerate(kb["Oran (%)"]):
    axs[0].text(v + 0.8, y, f"%{virgul(v)}", va="center", fontsize=8)
axs[0].set_xlabel("İlk sürümü araç şablonuyla (/init) başlayan %")
axs[0].set_title("(a) Köken", fontsize=9, loc="left"); axs[0].grid(axis="y", visible=False)
axs[0].set_xlim(0, max(kb["Oran (%)"].max() * 1.3, 10))
if len(ib):
    axs[1].scatter(ib["ilk_satir"], ib["satir"], s=14, color=RENK[1], alpha=0.75,
                   edgecolor="white", linewidth=0.6, label="Şablonla başlayan")
    ih = bil[~bil.init_ilk & (bil["commit_sayisi"] > 1)]
    axs[1].scatter(ih["ilk_satir"], ih["satir"], s=10, color=RENK[0], alpha=0.35,
                   edgecolor="white", linewidth=0.4, label="İnsan yazımı")
    m = max(g["satir"].quantile(0.99), 50)
    axs[1].plot([1, m], [1, m], color=IKINCIL, lw=0.8, ls="--")
    axs[1].set_xscale("log"); axs[1].set_yscale("log")
    axs[1].set_xlabel("İlk sürüm (satır)"); axs[1].set_ylabel("Güncel sürüm (satır)")
    axs[1].legend(frameon=False, fontsize=7.5, loc="upper left")
    axs[1].set_title("(b) İlk → güncel boyut", fontsize=9, loc="left")
fig.tight_layout(); fig.savefig(GORSEL / "Sekil4_Koken.png"); plt.close(fig)

# Şekil 5: kategori ısı haritası (şablon vs insan) — tek tonlu sıralı skala
fig, ax = plt.subplots(figsize=(4.6, 3.6))
km = kat.set_index("Kategori")[["Şablon (%)", "İnsan (%)"]]
im = ax.imshow(km.values, cmap="Blues", vmin=0, vmax=100, aspect="auto")
ax.set_yticks(range(len(km)), km.index); ax.set_xticks([0, 1], ["Şablonla başlayan", "İnsan yazımı"])
for i in range(km.shape[0]):
    for j in range(2):
        v = km.values[i, j]
        ax.text(j, i, f"{v:.0f}", ha="center", va="center", fontsize=8, color="white" if v > 60 else METIN)
ax.grid(False); fig.colorbar(im, ax=ax, fraction=0.05, label="Dosyaların %'si")
fig.tight_layout(); fig.savefig(GORSEL / "Sekil5_Kategoriler.png"); plt.close(fig)

# ======================= AS3: Bakım ve bayatlık =======================
OZ["bakim"] = {"commit_medyan": float(g["commit_sayisi"].median()),
               "tek_commit_%": wilson(int((g["commit_sayisi"] == 1).sum()), len(g)),
               "yz_izli_en_az_bir_%": wilson(int((g["yz_izli_commit"] > 0).sum()), len(g)),
               "ilk_commit_yz_izli_%": wilson(int(g["ilk_yz_izli"].sum()), len(g)),
               "yz_commit_payi_%": round(100 * g["yz_izli_commit"].sum() / max(g["commit_sayisi"].sum(), 1), 1)}
g["ilk_commit"] = pd.to_datetime(g["ilk_commit"], utc=True)
g["son_commit"] = pd.to_datetime(g["son_commit"], utc=True)
g["dosya_yasi_gun"] = (pd.Timestamp("2026-11-30", tz="UTC") - g["ilk_commit"]).dt.days
g["son_degisiklik_gun"] = (pd.Timestamp("2026-11-30", tz="UTC") - g["son_commit"]).dt.days
OZ["bakim"]["son_degisiklik_medyan_gun"] = float(g["son_degisiklik_gun"].median())
OZ["bakim"]["dosya_yasi_medyan_gun"] = float(g["dosya_yasi_gun"].median())

# Birincil ölçüt: geçmişte var olup artık bulunmayan (silinmiş/taşınmış) yollar + olmayan npm/make komutları.
# "Hiç var olmamış" yollar (çalışma anı dizinleri, gitignore, plan) ikincil ve gürültülü olduğundan ayrı raporlanır.
dog = pd.read_csv(SONUC / "bayat_referanslar_dogrulanmis.csv")
sayim = dog.groupby(["depo", "dosya", "gecmis"]).size().unstack(fill_value=0)
for k in ("silinmis_tasinmis", "hic_var_olmamis", "komut"):
    if k not in sayim:
        sayim[k] = 0
b = g.dropna(subset=["yol_ref"]).merge(sayim.reset_index(), on=["depo", "dosya"], how="left")
for k in ("silinmis_tasinmis", "hic_var_olmamis", "komut"):
    b[k] = b[k].fillna(0)
b["bayat"] = (b["silinmis_tasinmis"] + b["komut"]) > 0
b["ref_var"] = (b["yol_ref"] + b["npm_ref"] + b["make_ref"]) > 0
br = b[b["ref_var"]].copy()
den = pd.read_csv(SONUC / "elle_denetim_bayatlik.csv")
OZ["bayatlik"] = {
    "olculebilir_dosya": int(len(b)), "ref_iceren_dosya": int(len(br)),
    "bayat_dosya_%": wilson(int(br["bayat"].sum()), len(br)),
    "hic_var_olmamis_iceren_%": wilson(int((br["hic_var_olmamis"] > 0).sum()), len(br)),
    "yol_ref_toplam": int(b["yol_ref"].sum()),
    "silinmis_tasinmis_ref": int(b["silinmis_tasinmis"].sum()),
    "hic_var_olmamis_ref": int(b["hic_var_olmamis"].sum()),
    "komut_ref_toplam": int(b["npm_ref"].sum() + b["make_ref"].sum()), "komut_bayat": int(b["komut"].sum()),
    "silinmis_ref_orani_%": round(100 * b["silinmis_tasinmis"].sum() / max(b["yol_ref"].sum(), 1), 1),
    "elle_denetim_kesinlik": wilson(int((den["karar"] == "Doğru (bayat)").sum()), len(den)),
    "bicime_gore": {KISA[k]: wilson(int(v["bayat"].sum()), len(v)) for k, v in br.groupby("dosya") if len(v) >= 10},
}
OZ["kategori_denetimi"] = json.loads((SONUC / "elle_denetim_kategoriler.json").read_text(encoding="utf-8"))
# lojistik regresyon: bayat ~ log(satır) + log(commit) + dosya yaşı + şablon kökeni + log(depo dosya sayısı)
dsayi = agac.set_index("depo")["dosya_sayisi"]
br = br.assign(log_satir=np.log1p(br["satir"]), log_commit=np.log1p(br["commit_sayisi"]),
               yas_yil=br["dosya_yasi_gun"] / 365, log_depo_dosya=np.log1p(br["depo"].map(dsayi)),
               log_ref=np.log1p(br["yol_ref"] + br["npm_ref"] + br["make_ref"]),
               sablon=br["koken_ilk"].str.endswith("_init").astype(int)).dropna(
    subset=["yas_yil", "log_depo_dosya"])
X = sm.add_constant(br[["log_ref", "log_commit", "yas_yil", "sablon", "log_depo_dosya"]])
try:
    model = sm.Logit(br["bayat"].astype(int), X).fit(disp=0)
    reg = pd.DataFrame({"Değişken": X.columns, "β": model.params.values, "OR": np.exp(model.params.values),
                        "OR %95 GA alt": np.exp(model.conf_int()[0].values),
                        "OR %95 GA üst": np.exp(model.conf_int()[1].values), "p": model.pvalues.values}).round(4)
    md_tablo(reg, "tablo6_lojistik_bayatlik")
    OZ["lojistik"] = {"n": int(model.nobs), "pseudo_r2": round(float(model.prsquared), 3)}
except Exception as e:
    OZ["lojistik"] = {"hata": str(e)}

# Şekil 6: bayatlık — (a) commit sayısı gruplarına göre bayat dosya oranı (b) dosya yaşına göre
fig, axs = plt.subplots(1, 2, figsize=(7.2, 2.8), sharey=True)
for ax, (kol, kes, et, bas) in zip(axs, [
        ("commit_sayisi", [0, 1, 3, 10, 10**6], ["1", "2–3", "4–10", ">10"], "(a) Dosyanın commit sayısı"),
        ("dosya_yasi_gun", [-1, 90, 180, 365, 10**6], ["<3 ay", "3–6 ay", "6–12 ay", ">1 yıl"], "(b) Dosyanın yaşı")]):
    grp = pd.cut(br[kol], kes, labels=et)
    r = br.groupby(grp, observed=False)["bayat"].agg(["sum", "size"])
    ci = [wilson(s, n) for s, n in zip(r["sum"], r["size"])]
    ax.bar(et, [c[0] for c in ci], color=RENK[7], width=0.6)
    ax.errorbar(range(len(et)), [c[0] for c in ci], yerr=[[c[0] - c[1] for c in ci], [c[2] - c[0] for c in ci]],
                fmt="none", ecolor=IKINCIL, elinewidth=0.9, capsize=2)
    for x, (c, n) in enumerate(zip(ci, r["size"])):
        ax.text(x, 2, f"n={n}", ha="center", fontsize=7, color="white")
    ax.set_title(bas, fontsize=9, loc="left"); ax.grid(axis="x", visible=False)
axs[0].set_ylabel("Bayat referanslı dosya %")
fig.tight_layout(); fig.savefig(GORSEL / "Sekil6_Bayatlik.png"); plt.close(fig)

(SONUC / "analiz_ozeti.json").write_text(json.dumps(OZ, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
print(json.dumps(OZ, ensure_ascii=False, indent=1, default=str))

"""Şekil 1: Çalışmanın veri toplama ve analiz hattı."""
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from ortak import GORSEL, SONUC

oz = json.loads((SONUC / "analiz_ozeti.json").read_text(encoding="utf-8"))
n_depo = oz["orneklem"]["taranan"]
n_dosya = oz["dosya"]["toplam"]
n_bay = oz["benimseme"]["herhangi_kok"]

ADIMLAR = [
    ("1. Örneklem", f"GitHub arama API\n10 dil × 300 depo\n≥1000 yıldız, etkin\nn = {n_depo:,} depo".replace("n = 3,000", "n = 3.000")),
    ("2. Ağaç tarama", "Git tree API\n6 kök biçim +\n.cursor/rules, iç içe\ndosya tespiti"),
    ("3. İçerik/geçmiş", f"Güncel ve ilk sürüm\ncommit geçmişi\nYZ ortak-yazar izi\nn = {n_dosya:,} dosya".replace(",", ".")),
    ("4. Özellikler", "/init şablon imzası\n10 içerik kategorisi\nyol/komut referansı\n+ geçmiş doğrulaması"),
    ("5. Analiz", "Wilson GA, χ², MWU\nCliff δ, Fisher\nlojistik regresyon\nAS1 · AS2 · AS3"),
]
fig, ax = plt.subplots(figsize=(8.2, 1.9))
ax.set_xlim(0, 10.12); ax.set_ylim(0, 2); ax.axis("off")
w, gap = 1.88, 0.15
for i, (bas, ic) in enumerate(ADIMLAR):
    x = 0.05 + i * (w + gap)
    ax.add_patch(FancyBboxPatch((x, 0.1), w, 1.75, boxstyle="round,pad=0.02,rounding_size=0.08",
                                fc="#eaf2fc" if i != 4 else "#fdeee6", ec="#257de0" if i != 4 else "#f47230", lw=1.1))
    ax.text(x + w / 2, 1.62, bas, ha="center", va="center", fontsize=8.5, weight="bold", color="#191919")
    ax.text(x + w / 2, 0.85, ic, ha="center", va="center", fontsize=7.2, color="#333333", linespacing=1.35)
    if i < len(ADIMLAR) - 1:
        ax.annotate("", xy=(x + w + gap - 0.02, 0.95), xytext=(x + w + 0.02, 0.95),
                    arrowprops=dict(arrowstyle="-|>", color="#666666", lw=1))
fig.savefig(GORSEL / "Sekil1_Yontem_Akisi.png", dpi=220, bbox_inches="tight")
print("ok")

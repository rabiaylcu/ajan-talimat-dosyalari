# Ajan Talimat Dosyalarının Benimsenmesi, Kökeni ve Bayatlığı — Kaynak Kod

Yapay Zekânın Prensipleri dersi, Konu 16 ("Ajan talimat dosyalarının ampirik analizi").
Veriler 30 Kasım 2026'da GitHub REST API ile toplanmıştır.

## Kurulum
```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
gh auth login        # veya: export GITHUB_TOKEN=...
```

## Çalıştırma sırası
| Adım | Betik | Ne yapar | Çıktı |
|---|---|---|---|
| 1 | `01_depo_orneklemi.py` | 10 dil × 300 depo (≥1000 yıldız, 1.9.2026 sonrası push, fork/arşiv değil) | `veri/depolar.jsonl` |
| 2 | `02_agac_tarama.py` | Her deponun dosya ağacı; kökteki talimat dosyaları, sembolik bağlar, `.claude/`, `.cursor/rules/` | `veri/agac_ozet.jsonl`, `veri/agaclar/*.txt.gz` |
| 3 | `03_icerik_gecmis.py` | Güncel + ilk sürüm içerik, commit geçmişi, YZ ortak-yazar izi, `package.json`/`Makefile` | `veri/dosyalar.jsonl`, `veri/icerik/`, `veri/derleme/` |
| 4 | `04_ozellik_cikar.py` | Boyut, /init şablon imzası (köken), 10 içerik kategorisi, yönlendirme, bayat yol/komut adayları | `sonuclar/ozellikler.csv`, `sonuclar/bayat_referanslar.csv` |
| 4b | `04b_bayat_dogrula.py` | Bulunamayan her yol için commit geçmişi: *silinmiş/taşınmış* vs *hiç var olmamış* | `sonuclar/bayat_referanslar_dogrulanmis.csv` |
| 5 | `05_analiz.py` | Wilson GA, χ², Mann–Whitney, Cliff δ, Fisher, lojistik regresyon; Şekil 2–6 | `sonuclar/analiz_ozeti.json`, `sonuclar/tablo*.{csv,md}`, `../04_Gorseller/` |
| 6 | `06_yontem_semasi.py` | Şekil 1 (yöntem akışı) | `../04_Gorseller/Sekil1_Yontem_Akisi.png` |

Adım 1–3 ve 4b GitHub API kotası kullanır (saatte 5000 istek; toplam yaklaşık 45 dakika). Adım 4–6 çevrimdışı çalışır (yaklaşık 1 dakika).

## Elle denetimler
- `sonuclar/elle_denetim_bayatlik.csv`: rastgele 30 doğrulanmış bayat referans. 25'i doğru, kesinlik %83,3.
- `sonuclar/elle_denetim_kategoriler.csv` / `.json`: 15 dosya × 10 kategori. Uyum %86,7, Cohen κ = 0,73.

## Ana sonuçlar (`sonuclar/analiz_ozeti.json`)
- Depoların %41,0'ında kökte en az bir talimat dosyası var. AGENTS.md %34,1, CLAUDE.md %19,3.
- Bağımsız dosyaların %10,2'si /init şablonuyla başlamış; CLAUDE.md'de bu oran %40,7.
- Dosyaların %47,1'i en az bir YZ ortak yazarlı commit almış.
- Atıf içeren dosyaların %15,3'ü silinmiş/taşınmış yollara ya da depoda bulunmayan komutlara işaret ediyor.

## GitHub
Bu klasörün kod, veri ve sonuç kopyası: https://github.com/rabiaylcu/ajan-talimat-dosyalari

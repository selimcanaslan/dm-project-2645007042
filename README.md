# Müşteri Segmentasyonu

Online Retail II verisiyle müşteri segmentasyonu. SEED=7042 ile 50.000 işlem satırı seçilir. Veri temizliği, müşteri bazında RFM, grafikler ve K-means, hiyerarşik kümeleme ve DBSCAN deneyleri yeniden üretilir.

## Kurulum ve çalıştırma

Python 3.14.4 ile doğrulandı. İlk çalıştırmada paket kurulumu ve veri indirme için internet bağlantısı gerekir.

Önce depoyu klonlayıp proje klasörüne geçin.

```shell
git clone https://github.com/selimcanaslan/dm-project-2645007042.git
cd dm-project-2645007042
```

Ardından aşağıdaki kurulum ve çalıştırma komutlarını kullanın.

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

Linux / macOS:

```bash
python3.14 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python main.py
```

Linux ve macOS üzerinde ayrıca çalıştırma yapılmadı.

`main.py` veriyi UCI'den indirir, kaynak dosyanın SHA-256 değerini kontrol eder, analizi çalıştırır ve raporda kullanılan grafikleri oluşturur. Klasörler otomatik oluşturulur. Excel'in ilk okunması sonraki çalıştırmalardan daha uzun sürer. Sonraki çalıştırmalarda aynı kaynak, SEED ve örnek sayısına ait yerel önbellek kullanılır. Excel'den yeniden okumak için komutun sonuna `--refresh` eklenebilir.

UCI bağlantısı başarısız olursa aynı Excel dosyası otomatik olarak GitHub'daki yedek kopyadan indirilir. Her kaynak en fazla iki kez denenir. Hangi kaynaktan gelirse gelsin dosyanın SHA-256 değeri kontrol edilir. Ağ erişimi tamamen kapalıysa ilk kurulum ve veri indirme tamamlanamaz. Veri bir kez indirildikten sonra tekrar indirilmez.

## Çıktılar

- `results/figures/`: 6 veri inceleme ve 3 modelleme grafiği.
- `results/report_figures/`: PDF ve Word raporlarında kullanılan 7 PNG görseli.
- `results/tables/`: Temizlik, RFM, model karşılaştırması ve müşteri grubu tabloları.
- `results/tables/algorithm_subsample_comparison.csv`: Beş ortak müşteri alt örnekleminde K-means, Ward ve DBSCAN için tur bazında 15 sonuç.
- `results/tables/algorithm_subsample_summary.csv`: Her yöntem için silhouette ve Davies–Bouldin ortalaması ve standart sapması, ortalama küme dışı oranı ve geçerli tur sayısı.
- `results/run_summary.json`: SEED, kullanılan sürümler ve sonuç özeti.
- `data/processed/`: Müşteri bazında RFM ve küme atamaları.

Beklenen temel sonuçlar:

| Sonuç | Değer |
|---|---:|
| Ham veri satırı | 1.067.371 |
| Örneklenen satır | 50.000 |
| Temizlenmiş satış satırı | 37.858 |
| Müşteri sayısı | 4.617 |
| Eğitim / test müşterisi | 3.693 / 924 |
| Seçilen K-means küme sayısı | 2 |
| Test silhouette | 0,4286 |
| Test Davies–Bouldin | 0,9077 |

### Sonuçları kontrol etme

`main.py` bitince test sonuçlarını PowerShell'de şu komutla açabilirsiniz.

```powershell
Import-Csv .\results\tables\holdout_results.csv |
    Format-Table model,k,silhouette_euclidean,davies_bouldin_euclidean
```

`baseline_k3` satırı başlangıç modelini, `cv_selected_kmeans` satırı seçilen modeli gösterir. Yukarıdaki test değerlerini `cv_selected_kmeans` satırıyla karşılaştırın.

SEED, örnekleme ve model ayarları `data_inspection.py` içinde sabittir. Aynı Python ve paket sürümlerini kullanın. İşletim sistemi ve sayısal kütüphanelere bağlı küçük ondalık farklar olabilir.

RFM için referans tarih 10 Aralık 2011'dir. Frequency farklı fatura sayısı, Monetary örneklemde gözlenen pozitif satış toplamıdır. Satır örneklemesi müşterilerin tam alışveriş geçmişini içermez.

K-means için küme sayısı 3.693 eğitim müşterisinde beş katlı çapraz doğrulamayla seçilir. Başlangıç ve seçilen modeller 924 ayrı test müşterisinde değerlendirilir. Bu sonuçlar `holdout_results.csv` dosyasına yazılır.

K-means, Ward ve DBSCAN karşılaştırması beş ortak eğitim alt örnekleminde yapılır. Her turda üç yöntem de aynı 2.954 müşteriyi kullanır. Tur sonuçları ve özet değerler yukarıda listelenen iki karşılaştırma dosyasına yazılır. DBSCAN puanları kümeye atanan müşteriler üzerinden hesaplanır ve küme dışı oranı ayrıca gösterilir.

Veri kaynağı: [UCI Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii), [DOI: 10.24432/C5CG6D](https://doi.org/10.24432/C5CG6D). Lisans: CC BY 4.0.

Yedek indirme: [Aynı ham dosyanın sabitlenmiş GitHub kopyası](https://github.com/bonifasiusx/lrfm-analysis-online-retail-store/blob/8aa7b29ab32bf63eb4274f67645832e452125ebf/online_retail_II.xlsx).

- 9 Kasım ile 15 Kasım 2026 arası

    Ara rapor için veri inceleme ve ilk gruplandırma denemelerini toparladım.

    Müşteri numarası eksik olan kayıtları ve iptal satışlarını ayırınca elimde 37858 satış kaydı kaldı.

    Her müşterinin son alışverişini farklı fatura sayısını ve harcamasını kullanarak RFM tablosunu hazırladım.

    KMeans ile hiyerarşik kümeleme ve DBSCAN yöntemlerini denedim ve KMeans sonuçlarında iki grubun daha iyi ayrıldığını gördüm.

    Projeyi yeni bir Python ortamında çalıştırıp aynı sonuçları aldım ve README dosyasına çalıştırma adımlarını ekledim.

- 30 Kasım 2026

    Hiyerarşik kümelemede 2 ile 8 arasında küme sayıları denedim ve 42 sonuç elde ettim. Single iki kümeli denemede daha yüksek silhouette puanı aldı ama bir grupta sadece bir müşteri olduğu için Ward’ın grupları kampanya açısından bana daha uygun geldi. DBSCAN’de Öklid ve Manhattan uzaklıklarını karşılaştırdım ve daha az müşteri küme dışında kaldığı için Öklid’i ortak deneyde kullandım. Üç yöntemi aynı beş müşteri örneğinde denediğimde K-means en yüksek ortalama silhouette puanını ve Ward en düşük ortalama Davies–Bouldin değerini verdi. Sırada ön işleme adımlarının sonuçlara etkisini toparlayacağım.

- 3 Aralık 2026

    Log ekleyince silhouette puanının iyileştiğini ve Davies–Bouldin değerinin kötüleştiğini gördüm. Tekrar satırlarını silince satış toplamı 775,57 GBP azaldı ama silhouette neredeyse aynı kaldı. Bir müşteri için RFM hesabını elle yaptım ve iki satır aynı faturaya ait olduğu için sıklığı bir saydım. Beş makaleyi inceleyip bizim projeyle ortak yönlerini ve farklarını not ettim. Sırada yöntemleri ve deney düzenini raporda anlatacağım.

- 4 Aralık 2026

    K-means testini ve üç yöntemin ortak örneklem sonuçlarını raporda ayrı ayrı gösterdim. Testte iki kümeli K-means modeli iki ölçütte de daha iyi sonuç verdi. Ortak deneyde K-means en yüksek silhouette ortalamasını ve Ward en düşük Davies–Bouldin değerini verdi. Örneklemin sınırları ile gizlilik ve adillik konularını rapora ekledim ve README’de iki deneyin farkını açıkladım. Sırada projeyi temiz bir klasörde çalıştırıp sonuçları raporla karşılaştırmak var.

- 5 Aralık 2026

    Projeyi temiz bir klasörde yeni bir Python ortamıyla çalıştırdık. UCI adresi açılmayınca indirme betiği yedek kaynağa geçti ve dosyanın aynı olduğunu doğruladı. Temiz kurulumda üretilen sonuçları raporla karşılaştırdım ve kontrol ettiğim 43 değerin eşleştiğini gördüm. Rapordaki 6 grafik de yeniden üretilenlerle aynı çıktı. Sırada raporu son kez kontrol edip PDF olarak hazırlamak var.

- 6 Aralık 2026

    Final raporunu Word ve PDF olarak hazırladık. Deney tablolarını ve grafikleri raporda ayrı bölümlere yerleştirdik. Kaynakça hariç 12 sayfa olduğunu ve depo bağlantısının PDF’de açıldığını kontrol ettik. Sırada rapordaki bulguları PowerPoint sunumuna aktarmak var.

- 14 Aralık 2026

    README’deki komut başlangıç modeliyle seçilen modeli aynı tabloda gösteriyor. İki kümeli modelin testteki silhouette değeri 0,4286 ve Davies–Bouldin değeri 0,9077. Sırada projeyi temiz bir klasörde çalıştırıp canlı kod provasını yapmak var.

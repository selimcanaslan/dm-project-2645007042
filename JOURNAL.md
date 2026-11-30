- 9 Kasım ile 15 Kasım 2026 arası

    Ara rapor için veri inceleme ve ilk gruplandırma denemelerini toparladım.

    Müşteri numarası eksik olan kayıtları ve iptal satışlarını ayırınca elimde 37858 satış kaydı kaldı.

    Her müşterinin son alışverişini farklı fatura sayısını ve harcamasını kullanarak RFM tablosunu hazırladım.

    KMeans ile hiyerarşik kümeleme ve DBSCAN yöntemlerini denedim ve KMeans sonuçlarında iki grubun daha iyi ayrıldığını gördüm.

    Projeyi yeni bir Python ortamında çalıştırıp aynı sonuçları aldım ve README dosyasına çalıştırma adımlarını ekledim.

- 30 Kasım 2026

    Hiyerarşik kümelemede 2 ile 8 arasında küme sayıları denedim ve 42 sonuç elde ettim. Single iki kümeli denemede daha yüksek silhouette puanı aldı ama bir grupta sadece bir müşteri olduğu için Ward’ın grupları kampanya açısından bana daha uygun geldi. DBSCAN’de Öklid ve Manhattan uzaklıklarını karşılaştırdım ve daha az müşteri küme dışında kaldığı için Öklid’i ortak deneyde kullandım. Üç yöntemi aynı beş müşteri örneğinde denediğimde K-means en yüksek ortalama silhouette puanını ve Ward en düşük ortalama Davies–Bouldin değerini verdi. Sırada ön işleme adımlarının sonuçlara etkisini toparlayacağım.

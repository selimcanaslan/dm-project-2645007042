- 9 Kasım ile 15 Kasım 2026 arası

    Ara rapor için veri inceleme ve ilk gruplandırma denemelerini toparladım.

    Müşteri numarası eksik olan kayıtları ve iptal satışlarını ayırınca elimde 37858 satış kaydı kaldı.

    Her müşterinin son alışverişini farklı fatura sayısını ve harcamasını kullanarak RFM tablosunu hazırladım.

    KMeans ile hiyerarşik kümeleme ve DBSCAN yöntemlerini denedim ve KMeans sonuçlarında iki grubun daha iyi ayrıldığını gördüm.

    Projeyi yeni bir Python ortamında çalıştırıp aynı sonuçları aldım ve README dosyasına çalıştırma adımlarını ekledim.

- 30 Kasım 2026

    Hiyerarşik kümelemede 2 ile 8 arasında küme sayıları denedim ve 42 sonuç elde ettim. İki kümeli denemede Single daha yüksek silhouette puanı aldı ama kümelerden birinde sadece bir müşteri vardı. İki ayrı kampanya hazırlamak için Ward’ın oluşturduğu 929 ve 2764 kişilik gruplar bana daha uygun göründü.
# Otonom Devriye ve Akıllı Enerji Yönetim Robotu 🤖💡

*Bu proje, Dr. Öğr. Üyesi Hasan Serdar danışmanlığında Robotik dersi kapsamında geliştirilmiştir.*

Bu sistem, Webots simülasyon ortamında Python kullanılarak tasarlanmış otonom bir güvenlik ve enerji yönetimi robotudur.

## 🎯 Projenin Amacı
Robot, bir koridor boyunca otonom devriye gezerek belirli ışıklı istasyonları kontrol eder. Braitenberg algoritması ile engellerden kaçarak hedeflerine ulaşır. İstasyonlara vardığında:
* Ortamda hareketli bir varlık algılarsa ışığı açık bırakır ve bir sonraki hedefe yönelir.
* Ortamda hareket yoksa, enerji tasarrufu sağlamak amacıyla o bölgenin ışıklarını otomatik olarak söndürür ve devriyesine devam eder.

## ⚙️ Kullanılan Teknolojiler ve Mimari
* **Webots:** 3D Simülasyon ortamı ve Braitenberg engel kaçınma algoritması.
* **Python:** Robot navigasyonu, haberleşme ve durum makinesi mimarisi.
* **OpenCV & NumPy:** Robotun gömülü kamerası üzerinden ardışık kare farkı yöntemiyle hassas hareket algılama.

## 🚀 Nasıl Çalıştırılır?
1. Bu projeyi bilgisayarınıza indirin.
2. Python ortamınıza gerekli görüntü işleme kütüphanelerini kurun: 
   `pip install opencv-python numpy`
3. Webots programını açın ve proje klasörünün içindeki `worlds` dizininde bulunan `.wbt` uzantılı dünya dosyasını başlatın.
4. Kamerayı robota odaklayın ve Play tuşuna basarak devriyeyi izleyin!

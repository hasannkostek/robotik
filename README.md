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

<img width="1356" height="696" alt="image" src="https://github.com/user-attachments/assets/e4c3cf7b-fc8d-411f-a1fc-db9753f2ff2b" />

<img width="692" height="197" alt="image" src="https://github.com/user-attachments/assets/84431811-dadb-430d-80d1-33073427afc9" />

<img width="1350" height="691" alt="image" src="https://github.com/user-attachments/assets/6e2fb989-1f7f-4aed-8934-63df5c5afd4a" />

<img width="835" height="192" alt="image" src="https://github.com/user-attachments/assets/cd9c4e72-9f9b-4491-b89e-b46d690c03d2" />

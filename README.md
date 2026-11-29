# RailwaySafety — NovaVision paketi

Mevcut eğitilmiş YOLO11n `src/assets/best.pt` modelini kullanarak ray görüntülerinde
kusur tespiti yapar. Veri seti eğitimde kullanılır; uygulama çalışırken kod
görüntüyü `best.pt` modeline verir. Her çalıştırmada yeniden eğitim gerekmez.

Sınıflar modelin kendisinden okunur: `rail_crack`, `fastener_defect`,
`broken_sleeper`, `obstacle`. `fastener_defect` fiziksel gevşeklik ölçümü
değildir. Tespit çıkmaması hattın güvenli olduğu anlamına gelmez.

## Kullanım kapsamı

Bu depo AlfaSuite/NovaVision içindeki RailwaySafety paketini dağıtır.
Görüntü Storage'dan Image Load veya kamera/video için Video Feed ile alınır.
`apps/` klasöründeki yerel istemci, eğitim ve inceleme araçları geliştiricinin
bilgisayarında korunur; GitHub'a ve paket kurulumuna dahil edilmez.
`tests/` geliştirme testleri de aynı şekilde yalnızca yerelde tutulur.
`docs/` ayrıntılı inceleme ve test kayıtları raporda kullanılmak üzere
geliştiricinin bilgisayarında korunur; depoda dağıtılmaz.

Model yolu varsayılan `src/assets/best.pt`; farklı ağırlık için
`RAILWAY_SAFETY_MODEL_PATH` ortam değişkenini kullan. Bulunamazsa hata verir.

0.2.3 sürümünde ağırlık `src/` içine taşınmıştır. NovaVision component'i
yalnızca `src/` klasörünü aktarsa da modeli içerir. Paket güncellemesinden
sonra uygulamayı yeniden deploy et; eski deployment'ı yalnızca yeniden
çalıştırmak model dosyasını taşımaz.

## NovaVision uygulaması

RailwaySafety executor'ı, PyTorch ve Ultralytics içeren hedef NovaVision
çalışma imajında çalıştırılır. NovaVision SDK'sı platformdan sağlanır.
GPU dağıtımı hedef NovaVision CUDA imajıyla ayrıca doğrulanmalıdır.

Özel paket akışı:

```text
Video Feed ── image ──> RailwaySafety.inputImage
Video Feed ── image ──> Draw Bounding Box.inputImage
RailwaySafety.outputDetections ──> Draw Bounding Box.inputDetections
Draw Bounding Box ──> Draw Label ──> Video View
```

`outputDetections` ayrıca Draw Label tespit girişine bağlanır.
Alternatif olarak Models'e yüklenmiş aynı `best.pt`, hazır `YOLO Inference`
düğümünde seçilebilir.

Özel pakette zorunlu `inputImage` girişi Image Load / Video Feed görüntüsünü
alır (SDK medya/Redis taşıması dahil). Tek Image veya tek elemanlı Image listesi
kabul edilir; çoklu görüntü listesi reddedilir. Çıkışlar: `outputDetections` native
SDK Detection listesi, `detections` ayrıntılı JSON metni. Ayarlar confidence,
iou_threshold, device, image_size. Şema SDK ortamında
`src.models.PackageModel.PackageModel` sınıfından üretilir.

## Eğitim ve doğrulama

[Colab/yerel eğitim not defteri](notebooks/train_railway.ipynb) geliştirme
kaydı olarak korunur. Not defterinin veri denetimi hücresi, yalnızca yerelde
tutulan `apps/audit_dataset.py` aracını gerektirir. Yeni bir klonda bu araç
bulunmaz; not defteri AlfaSuite paketinin çalışması için gerekli değildir.

Mevcut validation metadata mAP50=0.80598, mAP50-95=0.42355; yeniden ölçüm
değildir. Bu çalışmada 184 test görüntüsünde yeniden ölçülen mAP50=0.83509,
mAP50-95=0.43335. Çatlak recall=0.54545; saha kullanımı için iyileştirilmelidir.
Eğitimde yalnızca 26 kırık travers nesnesi vardır. Veri kaynakları, ayrıntılı
değerlendirme ve yeniden eğitim gerekçeleri ayrı proje raporunda ele alınır.

## Geliştirici kontrolü ve teslim

```powershell
python -m pip wheel . --no-deps --wheel-dir dist
```

Wheel `novavision.package` ad alanını korur ve mevcut `best.pt` dosyasını
içerir. Mevcut `src/assets/best.pt` Git takibindedir; diğer eğitim ağırlıkları,
veri setleri ve çalışma çıktıları depoya eklenmez. `sdk` adlı genel PyPI paketi
gereksinimlerden çıkarılmıştır; gerçek `sdks.novavision` platformdan sağlanır.

`tests/` geliştirme kontrolleri yalnızca geliştiricinin bilgisayarında korunur;
GitHub'dan klonlanan depoda bulunmaz ve Flow çalışırken yürütülmez.
Yerel test dosyaları bulunan geliştirme ortamında `requirements-dev.txt`
bağımlılıkları kurularak `python -m pytest -q` ile çalıştırılabilir.
Üretim kullanımı için saha testi ve AlfaSuite dağıtım kontrolü gereklidir.

## 0.2.1: Flow editöründe görüntü girişi

`RailwayInputs.inputImage`, platformun çizim paketleriyle aynı doğrudan,
zorunlu şema referansını kullanır. Önceki iki isteğe bağlı giriş kaldırıldı.
Güncel paketi yükledikten sonra SDK ortamında PackageModel sınıfından
şemayı yeniden üret; platformdaki paket tanımını yenile ve eski Railway
Safety düğümünü kaldırıp yeniden ekle. `inputImage` girişini bağla:

```text
Image Load.outputImage ──> Railway Safety.inputImage
Image Load.outputImage ──> Draw Bounding Box.inputImage
Railway Safety.outputDetections ──> Draw Bounding Box.inputDetections
Draw Bounding Box.outputImage ──> Image View
```

Railway Safety'nin solunda giriş görünmüyorsa Flow hâlâ eski paket/şema
tanımını kullanıyor olabilir. Kutu çizimi için `detections` JSON metnini değil,
`outputDetections` listesini seç.

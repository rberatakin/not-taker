# Not Taker

**Windows için Türkçe toplantı notları · 0.5.0-beta.1**

Toplantıdan çıkınca önce neye karar verildiğini ve sıradaki işi gör. Bir ifade şüpheli gelirse saatine tıkla, ilk dökümdeki karşılığını kontrol et. İstersen tüm konuşmayı zaman sırasıyla oku.

![Kurgusal bir toplantının kısa özeti ve işaretlenebilir görevi](docs/summary.png)

[Örnek not](examples/meeting.md) · [Kurulum](#kurulum) · [Gizlilik](PRIVACY.md) · [Katkı rehberi](CONTRIBUTING.md) · [Kaynaklar](THIRD_PARTY.md)

## Görüşme bitince

**Kaydı durdur** düğmesinden sonra uygulama sesi bilgisayarda yazıya çevirir. Aynı dökümden üç farklı not oluşturabilirsin.

| İhtiyacın | Seçim | Sonuç |
| --- | --- | --- |
| Hızlıca gözden geçirmek | Kısa özet | En fazla beş alıntı. Gündem, açık karar ve sıradaki iş öncelikli. |
| Ayrıntıları kaybetmeden çalışmak | Ayrıntılı not | Dökümdeki cümleler başlıklara ayrılır. Eklediğin katılımcılar ve kişisel notlar dahil edilir. |
| Söyleneni kontrol etmek | Tam döküm | Zaman sırası ve mikrofon veya sistem kanalıyla ilk metin. |

![Aynı görüşmeden üç farklı çıktı seçme ekranı](docs/choose.png)

**Düzenle** ile metni düzelt. Görevin kutusuna tıklayarak tamamlandı olarak işaretle. Bir türdeki düzenlemeler yalnızca o türde saklanır. Döküm içeren toplantılarda **Kaynağı gör** ilk metni açar. Aynı saniyede birden fazla konuşma varsa vurgulanan satırları birlikte kontrol et.

- **Kaydet** veya Ctrl+S tam dökümü ve o toplantının oluşturulmuş tüm notlarını yerel geçmişe ekler. Aramada toplantı başlığını kullan.
- **Dışa aktar** yalnızca açık notu Word, PDF veya Obsidian uyumlu Markdown dosyasına yazar. Yeni toplantılarda seçtiğin son klasörü önerir. Geçmişteki toplantılarda ilgili notun klasörünü hatırlar. Önceki klasör kayıpsa yeniden seçmeni ister. Aynı isim varsa yeni bir dosya oluşturur. Word kurulumu gerekmez.
- **AI için hazırla** düzenlenebilir bir yönerge sunar. Varsayılan seçenekte toplantı metni bulunmaz. İstersen notu veya dökümü ekleyip gözden geçirdikten sonra panoya kopyalarsın.

## Kurulum

**Windows 11 x64 · Standart CPython 3.13 x64 · CPU** 

1. Bilgisayarında Python 3.13 x64 yoksa [Python'un resmî Windows sayfasından](https://www.python.org/downloads/windows/) kur. Standart sürümü seç ve `Add Python to PATH` seçeneğini işaretle. Bu beta 32 bit, ARM64, serbest iş parçacıklı Python, macOS veya Linux üzerinde desteklenmiyor.
2. Kaynak ZIP'ini yerel, yazılabilir ve eşitlenmeyen yeni bir klasöre çıkar. **Kur.cmd** dosyasına çift tıkla. İndirme bilgisini incele, onaylıyorsan **E** yazıp Enter'a bas. Git, Visual Studio, yönetici yetkisi veya PowerShell ayarı değişikliği gerekmez.
3. Kurulum tamamlandığında **Baslat.cmd** dosyasını aç. **Örnek toplantıyı dene** düğmesiyle kayıt yapmadan tüm not türlerini dene.

Kurulum betiği bu klasöre ayrı bir Python ortamı kurar. PyPI üzerinden SHA-256 değerleri sabitlenmiş 27 paket ile SYSTRAN'ın Hugging Face deposundan Base modelini (yaklaşık 148 MB) indirir. Kurulum sırasında internet gerekir. Model bilgisayarında kalır. Uygulama kendiliğinden model indirmez.

**Bu beta kaynak kodu ve imzasız komut dosyaları içerir.** Windows güvenlik uyarısı gösterebilir. Yalnız güvendiğin kaynaktaki dosyaları inceleyip doğruladıktan sonra çalıştır. Güvenlik korumalarını kapatma. SHA-256 değerleri dosya bütünlüğünü denetler, yayıncının kimliğini kanıtlamaz.

### İsteğe bağlı kontroller

PowerShell'i kaynak klasöründe aç. İlk komut yalnızca ön koşulları inceler. İkinci komut kurulu Base dosyalarını çevrimdışı doğrular. Son komut isteğe bağlı daha ayrıntılı Small modelini (yaklaşık 486 MB) indirir.

```powershell
.\Kur.cmd --check
.\.venv\Scripts\python.exe -s -B -X utf8 setup_models.py base --verify-only
.\.venv\Scripts\python.exe -s -B -X utf8 setup_models.py small
```

Small kurduktan sonra uygulamayı yeniden aç ve **Ayarlar** bölümünden modeli seç. Ses çözümleme, dört işlemci iş parçacığıyla INT8 kullanır. GPU gerekmez. Yalnız Windows x64 ve Python 3.13.14 ile sınandı. Eski işlemciler ve her WASAPI sürücüsü için uyumluluk garantisi yoktur. Mikrofon ve WASAPI çıkışı seçilemezse örnek toplantı ve yazılı notlarla çalışabilirsin.

Kurulum için paket ve modellerin kaplayacağı alana ek olarak kayıt sırasında en az 2 GiB boş yer gerekir. Hata mesajlarını görmek için klasörde `.\.venv\Scripts\python.exe -s -B -X utf8 app.py` komutunu kullan.

## İlk izinli kayıt

1. Başlığı şimdi veya kayıt sürerken düzenle. Görüşme sırasında kendi notlarını da yazabilirsin. Toplantı uygulamasının sesini duyduğun çıkışı ve doğru mikrofonu seç. Listeler açılışta yenilenir.
2. Katılımcılardan izin al. Seçtiğin çıkıştaki diğer sesler ve bildirimler de kayda girer.
3. **Ses kaydını bilgisayarımda sakla** varsayılan olarak kapalıdır. Sesin kalmasını istiyorsan katılımcıların ayrıca izniyle başlatmadan önce seç. Aksi halde geçici sesler çözümleme sonunda silinmeye çalışılır.
4. Katılımcı onayını işaretle. **Kaydı başlat** ile cihazları doğrula. Bitirdiğinde **Kaydı durdur** düğmesine bas. Pencereyi küçültmek de kaydı durdurur. Bir kayıt en fazla 60 dakika sürer. İşlem tamamlanana kadar uygulamayı açık tut.
5. Not türünü seç ve sonucu gözden geçir. Geçmişe kaydetmeden pencereyi kapatırsan metin kaybolabilir.

### Kaydı ve notu yeniden bul

Geçmişte başlığa bir kez tıkla. **Notları aç** okuma alanını genişletir. **Kaydı aç** saklanan sesin mikrofon veya sistem kanalını seçtirir. **Klasörü aç** son çıktının klasörünü, o yoksa bağlı kaydın klasörünü açar. Kayıt klasörüne doğrudan **Kaydı aç** penceresinden de ulaşabilirsin. Dosya yoksa uygulama bunu gösterir.

**Konuşmacıları adlandır** ile bir kanala tek ad ver. Örneğin mikrofonu “Ece”, sistemi “Tasarım ekibi” olarak etiketleyebilirsin. Bu görünüm ayrıntılı nota, tam döküme ve bunların çıktısına yansır. Kısa özet yalnız zaman kodlarını gösterir. İlk metin ve ses kanalları korunur.

## Sınırlar

- Konuşma tanıma, **faster-whisper** ile yerel CPU üzerinde çalışır. GPU veya ücretli API gerekmez. İşlem süresi kaydın uzunluğuna ve bilgisayarına bağlıdır. Türkçe konuşmadaki İngilizce terimler için kişisel sözlük ipucu verir. İsim ve sayı hatalarını düzeltmen gerekebilir.
- **Özet, Türkçe kurallarla seçilen cümlelerden oluşur.** Üretken dil modeli kullanılmaz. Kurallar öneriyi karar sanabilir, çelişkileri kaçırabilir veya bir görevi atlayabilir. “Açık bir karar ifadesi bulunamadı” uyarısı yalnızca tanınan bir ifade olmadığını söyler. Kararları paylaşmadan önce kaynağı doğrula.
- Mikrofon ve Sistem ses kanallarıdır. Uygulama kişilerin kimliğini sesten belirlemez. İki kanala aynı ses düşerse tekrarlar oluşabilir.
- Mikrofon uyarısı ilk açılışta kapalıdır. Açarsan uygulama çalışırken Windows'taki mikrofon etkinliğini izler ve hazırlık önerir. Kendiliğinden kayıt yapmaz veya çevrimiçi bir toplantıya katılmaz.
- Geçmiş şifresizdir. İlk kayıttan önce [veri ve saklama koşullarını](PRIVACY.md) oku. Gizli görüşmelerde kullanma.

## Sorun giderme

| Durum | Kontrol |
| --- | --- |
| Model gerekli | Kurulum komutunu aynı kullanıcı hesabıyla çalıştır, modeli doğrula ve uygulamayı yeniden başlat. |
| Kayıt düğmesi pasif | Modeli, her iki ses kaynağını ve katılımcı onayını kontrol et. Cihaz değişince onay sıfırlanır. |
| Karşı taraf yazıya dökülmedi | Görüşme uygulamasının çıkışını ve seçtiğin WASAPI çıkışını karşılaştır. Sessiz çıkışta veri gelmeyebilir. |
| Paket bulunamadı veya hash uyuşmadı | Windows x64 ve Python 3.13 kullandığını doğrula. Hash kontrolünü kaldırma. Hata sürerse hassas bilgileri temizleyerek bildir. |
| Çıktı klasörü reddedildi | Windows kullanıcı dizinin altında yeni ve eşitlenmeyen kişisel bir alt klasör seç. Proje, uygulama verisi, OneDrive ve bazı korunan dizinler engellenir. |

Test komutları ve hata bildirim yöntemi [katkı rehberinde](CONTRIBUTING.md). [Değişiklikler](CHANGELOG.md) ve [bağımlılık tablosu](docs/DEPENDENCIES.md) ayrıca incelenebilir.

## Fikir ve destek

**Idea & inspiration: Enes Umur Gökçek**

İlk fikri paylaşan Enes Umur Gökçek’e teşekkürler. Kullanılan araçların, tasarım referanslarının ve geliştirme desteğinin dökümü [kaynaklarda](THIRD_PARTY.md).

[Buy me a coffee](https://buymeacoffee.com/beratakin) · Destek tamamen isteğe bağlıdır. Tüm özellikler ücretsizdir. Ana ekranda **Ayarlar** yanındaki fincan simgesi ve ayarlardaki destek bağlantısı yalnızca tıkladığında tarayıcını açar.

## Lisans

Not Taker [MIT Lisansı](LICENSE) ile yayımlanır. Üçüncü taraf bileşenler [kendi lisanslarına](THIRD_PARTY.md) tabidir.

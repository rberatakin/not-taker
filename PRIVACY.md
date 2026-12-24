# Verilerin nerede tutuluyor?

Uygulamayı yalnızca açık izin aldığın kişisel görüşmelerde kullan. Kayda başlamadan önce sesin nasıl kullanılacağını, kimlerin erişeceğini ve ne kadar saklayacağını katılımcılarla konuş. Saklama ve paylaşma için ayrıca izin gerekebilir. Uygulama katılımcılara otomatik bildirim göndermez.

## Kayıttan önce ve kayıt sırasında

- Başlangıçta Windows'taki ses aygıtları listelenir. Kayıt için mikrofon ve bir WASAPI çıkışı seçmen, izin kutusunu işaretlemen ve son onayı vermen gerekir.
- Mikrofon uyarısı isteğe bağlıdır. Açıldığında Windows Core Audio üzerinden etkin giriş oturumlarını denetler. Bu kontrol ses içeriğini kaydetmez. Mikrofon etkinliği bir toplantı olduğunu kanıtlamaz.
- Sistem kanalı, seçilen çıkışa yönlendirilen diğer uygulamaları ve bildirimleri de içerebilir. Uygulama tek konuşmayı ayıramaz. Ekran görüntüsü veya kamera kaydı yapmaz.
- Küçültme veya aygıt hatası kaydı durdurabilir. İşlem yarıda kalırsa metin eksik olabilir.

## Yerel saklama

Windows'ta **Win + R** ile `%LOCALAPPDATA%\NotTakerBeta05` dizinine gidebilirsin.

| Konum | İçerik ve saklama |
| --- | --- |
| `audio` | İşlem sırasında iki geçici WAV dosyası. **Ses kaydını bilgisayarımda sakla** varsayılan olarak kapalıdır. Uygulama işlem sonunda geçici sesleri silmeye çalışır. Kesinti veya disk hatası sonrasında dosya kalabilir. **Kayıtlarım** ile kontrol et. |
| `data/meetings.sqlite3` | **Kaydet** ile başlık, tarih, katılımcılar, tam döküm, kendi notların, verdiğin kanal adları ve oluşturulan türler şifresiz saklanır. Saklanan sesin oturum kimliği ile son çıktı klasörü de kayda bağlanabilir. Geçici ses temizlenemezse geçmişe yalnız uyarı bilgisi eklenir, oturum kimliği eklenmez. Kısa özette Kaydet'e bastığında da tam döküm geçmişe girer. |
| `data/preferences.ini` | Seçilen aygıtlar, sözlük, dil, model, uyarı tercihi ve son çıktı klasörü gibi ayarlar. |
| `models` | Açıkça kurduğun Base veya Small model dosyaları. |
| Seçtiğin çıktı klasörü | Yalnız dışa aktardığın görünüm. Word, PDF ve Markdown dosyaları ayrıca kalır. Bulutla eşitlenen bir konumu seçersen ilgili eşitleme hizmeti dosyayı yükleyebilir. |

**Açık notu geçmişten kaldır** yalnız ilgili yerel geçmiş kaydını kaldırır. Ses dosyalarını, dışa aktarılan belgeleri, yedekleri ve pano geçmişini ayrıca yönet. Dosya silme işlemi adli düzeyde imha garantisi vermez. Kaynak klasörünü silmek uygulama verilerini kaldırmaz.

Ses kaydını da saklamak istiyorsan **Ses kaydını bilgisayarımda sakla** seçeneğini o toplantı için ayrıca aç. Geçmişe bir bağlantı eklemek için notu kaydet. **Kayıtlarım** bölümünde v0.5 profilindeki sesleri görebilirsin. Ses dosyasını açtığında Windows'un varsayılan oynatıcısı çalışır. Oynatıcının kendi gizlilik ayarları ve son kullanılan dosyalar listesi geçerli olabilir. Uygulama önceden kaydedilmiş eski sürüm toplantılarını taşımaz.

## Ağ ve paylaşım

Kurulumda Python paketleri PyPI'dan, seçtiğin model Hugging Face üzerinden SYSTRAN'dan ve bu sağlayıcıların dosya sunucularından gelir. Sağlayıcılar IP adresi ve indirilen dosya gibi bağlantı bilgilerini görebilir. Ses tanıma için yerel model yüklenir. Uygulama otomatik bir harici özet servisi çağırmaz.

Ayarlar bölümündeki **Buy me a coffee** bağlantısı yalnızca tıkladığında dış tarayıcıya sabit destek adresini iletir. Nota veya kullanıcı hesabına ait bilgi eklenmez. Site kendi gizlilik koşullarını uygular. Ödeme ya da üyelik gerekmez.

**AI için hazırla** içinde yalnızca yönerge varsayılandır. Metin eklemek ve sistem panosuna kopyalamak senin kararındır. Windows pano geçmişi ve cihazlar arası eşitleme açık olabilir. Başka bir uygulamaya yapıştırdığın metin o hizmetin veri koşullarına tabi olur.

Hata bildirirken gerçek ses, not, döküm, kullanıcı adı, klasör yolu, kişisel sözlük, ekran görüntüsündeki özel bilgi veya ayar dosyası paylaşma. Kurgusal toplantıyla yeniden üret.

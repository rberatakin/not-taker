# Betayı deneme ve geri bildirim

İlk deneme için mikrofon açmana gerek yok. **Örnek toplantıyı dene** ile başla. Ece ve Deniz kurgusal kişilerdir.

1. Kısa özette yardım bağlantısıyla ilgili kararı ve cuma gününe kadar hazırlanacak taslağı bul.
2. **Kaynağı gör** ile ilk dökümü aç ve 00:23 satırındaki kararı doğrula. Görev kutusunu işaretle.
3. **Ayrıntılı not** türüne geç. Mobil sürümle ilgili ifadenin karar diye sunulmadığını kontrol et.
4. **Tam döküm** türüne geç. Sekiz satırı zaman sırasıyla görmelisin. İlk türe dönünce görev işareti korunmalı.
5. Kurgusal veriyi kaydedip geçmişten aç. İstersen tek bir kişisel test klasörüne Word, PDF ve Markdown olarak aktar.

## Sorun bildirimi

Sorunu açıklarken sürüm, Windows ve Python sürümü, kullandığın not türü, beklediğin sonuç ve gerçekleşen sonucu ekle. En kısa tekrarlama adımlarını ve kurgusal örneği ver. Bilgi sızıntısı şüphesinde hassas verileri genel bir issue'ya koyma. Varsa deponun özel güvenlik bildirim kanalını kullan.

## Yerel testler

[Kurulumu](README.md#kurulum) tamamladıktan sonra PowerShell'de proje kökünden çalıştır.

```powershell
.\.venv\Scripts\python.exe -s -B -X utf8 -m unittest discover -s . -p "test_*.py" -v
.\.venv\Scripts\python.exe -s -B -X utf8 qa_record.py
.\.venv\Scripts\python.exe -s -B -X utf8 qa_flow.py
```

- Model ve örnek ses olmadan 3 isteğe bağlı test atlanır. Testler kurulum yapmaz.
- Sessiz giriş testi Base modelini kullanır. İki İngilizce tanıma testi için ilgili model ve [SYSTRAN'ın herkese açık örneği](https://github.com/SYSTRAN/faster-whisper/blob/v1.2.1/tests/data/jfk.flac) gerekir. Örneği kendin sağlamayı seçersen `%LOCALAPPDATA%\NotTakerBeta05\samples\sample-en.flac` konumunu kullan. Testler dosyanın SHA-256 değerini doğrular. Gerçek toplantı kaydı kullanma.
- `qa_record.py` sahte iki kanalla onayı, kayıt sırasında başlık ve not düzenlemeyi, durdurmayı, geçici dosya temizliğini, saklanan sesin geçmişe bağlanmasını ve kaydetmeden çıkışı sınar. `qa_flow.py` görünmeyen bir Qt penceresinde tür değişimini, düzenlemeyi, geçmişi ve çıktı dosyalarını denetler. Ürettiği kurgusal dosyalar `%LOCALAPPDATA%\NotTakerBeta05QA` altında kalır. Gerçek pano veya ses sürücüsü kullanılmaz.
- Test verisi, yerel yollar ve indirilen dosyalar repoya eklenmemeli. Yeni bir dosya gerekiyorsa önce içeriğini incele. Bu proje varsayılan olarak yalnızca `.gitignore` içindeki açık listeyi izler.

Katkı göndermeden önce [MIT Lisansı](LICENSE) koşullarını oku. Her değişikliği tek konuyla sınırla, test ve kurgusal örnek ekle. Gerçek toplantı verisi içeren PR gönderme.

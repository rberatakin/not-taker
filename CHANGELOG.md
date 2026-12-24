# Sürüm notları

## 0.5.0-beta.3

- Ayarlara isteğe bağlı Turbo CPU ve NVIDIA GPU seçenekleri eklendi. İlk kurulum yine yalnız Base indirir. Yeni model ve NVIDIA paketleri ayrıca kurulabilir.
- GPU çözümlemesinde yakalanan çalışma zamanı hatasında iki kanal Turbo CPU ile yeniden denenir. GPU uyumluluğu ve model bütünlüğü kayıttan önce denetlenir.
- Açık görevler, önceden verilmiş bir kararı teyit eden ifadeler ve dolaylı sorular için Türkçe ayrım kuralları güncellendi. Kısa özette atlanan bölümler olduğunda ayrıntılı nota yönlendirme gösterilir.
- Otomatik konuşmacı tanıma yoktur. Özet ve görevler gözden geçirilmesi gereken yerel taslaklardır.

## 0.5.0-beta.2

- Yeni profilde kişisel sözlük boş başlar. Kaydedilmiş sözlük ayarları korunur.
- Base ilk geçişte üç arama yolunu karşılaştırır. Bu değişiklik CPU süresini artırabilir.
- Uzun tekrarlar algılandığında ilgili aralık sözlüksüz bir kez daha çözümlenir. Yeni metin veya başarısızlık uyarısı tam dökümde işaretlenir.
- Kontrol gerektiren bölümler görev ve karar çıkarımına alınmaz. Uyarı sayısı notta, ilgili satırlar tam dökümde yer alır.
- Yeni kısa özet ve ayrıntılı notlarda zaman ve ses kanalı etiketleri kaldırıldı. Tam döküm ve ilk kaynak korunur. Eski kayıtlar otomatik olarak değiştirilmez.
- Aynı kanalda bitmemiş bir cümlenin yakın devamı birleştirilir. Araştırma ve sorgulama görevleri doğrudan sorulardan ayrılır. Sınıflandırma kural tabanlıdır ve gözden geçirilmelidir.

## 0.5.0-beta.1

Windows x64 ve CPython 3.13 için ilk GitHub beta adayı.

- Kayıt sırasında başlık ve kişisel notlar düzenlenebilir.
- Ses saklama açıkça seçilir. Kaydedilmiş bir nota bağlı mikrofon ve sistem sesleri geçmişten açılabilir.
- Kısa özet, ayrıntılı not ve tam döküm akışı korunur. Kanal adları isteğe bağlıdır ve konuşmacı ayrıştırması yapılmaz.
- Kayıt ve arayüz komutları için yanlış görev önerileri azaltıldı. Özet kuralları yine de yanılabilir.
- Klasör seçimi Ayarlar'a da eklendi. Yerel geçmiş ile dışa aktarılan belgeler ayrı yönetilir.
- Kur.cmd ayrı Python ortamı kurar, sabit paketleri ve Base modelini doğrular.
- Destek bağlantısı yalnız kullanıcının tıklamasıyla açılır. Tüm özellikler ücretsizdir.

Önceki deneme sürümlerinin verileri bu sürüme kendiliğinden aktarılmaz. Geçmiş şifresizdir. Tek oturum 60 dakika ile sınırlıdır. Ayrıntılar [gizlilik belgesinde](PRIVACY.md).

"""Synthetic Turkish transcript fixtures only. No device, model or file access."""
import unittest

from minutes import generate


SAMPLE = """- **00:02 · Sistem** Günaydın, sesim geliyor mu?
- **00:06 · Mikrofon** Prototipte iki farklı ekran var. Mavi tasarımı kullanmaya karar verdik.
- **00:18 · Sistem** İrem salı günü çizimleri paylaşacak. Ben de listeyi göndereceğim.
- **00:34 · Mikrofon** Bütçe 12.500 TL olarak hesaplandı.
- **01:03 · Sistem** Test sunucusu için erişim bekliyoruz.
- **01:25 · Mikrofon** Tarihi değiştirelim mi?
- **01:45 · Sistem** Müşteri ikinci bir görüşme istedi.
- **02:01 · Mikrofon** İrem salı günü çizimleri paylaşacak."""


class MinutesTests(unittest.TestCase):
    def test_recording_controls_are_not_actions(self):
        rows = [
            "Kaydı durduracağım.", "Şimdi kaydı durduracağım.",
            "Uygulamayı kapatacağım.", "Ses kaydını burada sonlandıracağım.",
            "Mikrofonu açalım.", "Şimdi kaydı durdur butonuna basacağım.",
            "Dosyayı açacağım.", "Şimdi pencereyi küçülteceğim.",
        ]
        raw = "\n".join(f"- **00:{i:02d} · Mikrofon** {row}" for i, row in enumerate(rows))
        self.assertEqual(generate("verbatim", raw), "## Tam döküm\n\n" + raw)
        full = generate("full", raw)
        brief = generate("brief", raw)
        for row in rows:
            self.assertIn(row, full)
        for note in (brief, full):
            self.assertNotIn("## Sonraki adımlar", note)
            self.assertNotIn("## Öneriler", note)
            self.assertIn("Açık bir karar ifadesi bulunamadı.", note)
        self.assertIn("Öne çıkan bir konu bulunamadı.", brief)
        self.assertNotIn("## Gündem", brief)
        self.assertNotIn("## Öne çıkanlar", brief)

    def test_ambiguous_future_and_opinion_are_not_commitments(self):
        for text in ("Birazdan çıkacağım.", "Bugün kahve içeceğim.", "Şimdi bakacağım.",
                     "Bence güzel.", "Önerim yok.", "Belki listeyi göndereceğim.",
                     "Yarın yağmur yağacak.", "Sonuçları göreceğiz."):
            for mode in ("brief", "full"):
                with self.subTest(text=text, mode=mode):
                    note = generate(mode, text)
                    self.assertNotIn("## Sonraki adımlar", note)
                    self.assertNotIn("## Öneriler", note)
                    self.assertIn("Açık bir karar ifadesi bulunamadı.", note)

    def test_keep_real_work_alongside_recording_chatter(self):
        raw = ("- **00:16 · Mikrofon** Şimdi kaydı durduracağım. "
               "Toplantı notlarını yarın paylaşacağım.\n"
               "- **00:19 · Sistem** Yeni tasarımı onayladık.\n"
               "- **00:22 · Sistem** Kaydı izinli ekibe göndereceğim.")
        for kind in ("brief", "full"):
            note = generate(kind, raw)
            self.assertEqual(note.count("- [ ]"), 2)
            self.assertIn("Toplantı notlarını yarın paylaşacağım.", note)
            self.assertIn("Kaydı izinli ekibe göndereceğim.", note)
            self.assertIn("Yeni tasarımı onayladık.", note)
            self.assertNotIn("Açık bir karar ifadesi bulunamadı.", note)
        self.assertNotIn("durduracağım", generate("brief", raw))
        self.assertEqual(generate("full", raw).count("00:16 · Mikrofon"), 0)
        for line in ("Uygulama açılmıyor.", "Mikrofonu açarken hata alıyoruz.",
                     "Uygulamayı kapatırken veri kaybı oluyor."):
            self.assertIn(line, generate("brief", line))

    def test_small_talk_only(self):
        brief = generate("brief", "Merhaba. Teşekkürler.")
        self.assertIn("Öne çıkan bir konu bulunamadı.", brief)
        self.assertNotIn("## Öne çıkanlar", brief)
        self.assertIn("Açık bir karar ifadesi bulunamadı.", brief)
        self.assertIn("## Kişisel notlar", generate("brief", "Merhaba.", "Kontrol listesi"))

    def test_new_members_demo(self):
        demo = """- **00:01 · Mikrofon** Bugün yeni üyelerin ilk hafta deneyimini ve destek taleplerini konuşuyoruz.
- **00:04 · Sistem** Yardım bağlantısını kurulum ekranına taşımaya karar verdik.
- **00:12 · Mikrofon** Deniz cuma gününe kadar yeni taslağı hazırlayacak.
- **00:20 · Sistem** Mobil sürüm için henüz karar vermedik.
- **00:32 · Mikrofon** İlk denemeye hangi kullanıcıları çağıracağız?
- **00:39 · Sistem** Önerim iki farklı karşılama metni deneyelim."""
        brief = generate("brief", demo)
        full = generate("full", demo)
        for body in (brief, full):
            self.assertTrue(body.startswith("## Gündem"))
            self.assertLess(body.index("Bugün yeni üyelerin"), body.index("## Kararlar"))
            decisions = body.split("## Kararlar\n\n")[1].split("\n\n")[0]
            self.assertIn("taşımaya karar verdik.", decisions)
            self.assertNotIn("Mobil sürüm", decisions)
            self.assertIn("Deniz cuma gününe kadar yeni taslağı hazırlayacak.", body)
            self.assertEqual(body.count("- [ ] "), 1)
            self.assertIn("## Sorular", body)
        self.assertIn("## Öneriler", full)
        self.assertIn("Mobil sürüm için henüz karar vermedik.", full)

    def test_modes(self):
        brief, full, raw = [generate(m, SAMPLE, "Yedek renk yeşil.", "İrem, Ali")
                            for m in ("brief", "full", "verbatim")]
        self.assertEqual(raw, "## Tam döküm\n\n" + SAMPLE)
        self.assertLess(len(brief), len(full))
        self.assertIn("İrem, Ali", full)
        self.assertEqual(full.count("## Görüşülen konular"), 1)
        for content in ("Prototipte", "12.500 TL", "Müşteri ikinci"):
            self.assertIn(content, full)
        for body in (brief, full):
            self.assertNotRegex(body, r"\d+:\d+|Mikrofon|Sistem")
        self.assertIn("## Riskler ve engeller", full)
        self.assertIn("Mavi tasarımı kullanmaya karar verdik.", full)
        self.assertIn("Mavi tasarımı kullanmaya karar verdik.", brief)
        self.assertIn("- [ ] İrem salı günü çizimleri paylaşacak.", brief)
        self.assertEqual(brief.count("çizimleri paylaşacak."), 1)
        self.assertEqual(full.count("çizimleri paylaşacak."), 2)
        self.assertIn("- [ ] Ben de listeyi göndereceğim.", full)
        self.assertIn("Tarihi değiştirelim mi?", full)
        self.assertIn("Yedek renk yeşil.", full)
        self.assertNotIn("Yedek renk yeşil.", raw)
        for text in (brief, full, raw):
            self.assertTrue(text.startswith("## "))
            self.assertNotIn("\n# ", text)

    def test_no_commitment(self):
        for sentence in (
            "Henüz bir karar alınmadı.", "Bugün karar vermedik.", "Karar yok.",
            "Cuma gününe karar verdik mi?", "Cuma gününe karar verdik mi",
            "Yarın onay verebiliriz.", "Bence kabul edelim.", "Bütçeyi onaylamadık.",
            "Belki kampanyayı başlatacağız.", "Elif sunumu göndermeyecek.",
            "Fiyatı açıklamayacağım.", "Yarın yazmayacağız.", "Elif kararı iletecek mi?",
            "Önerim şu, dosyayı ben hazırlayacağım.", "Uygun olursa raporu hazırlayacağım.",
            "Ali “testi yapacağım” dedi.", "Onay gelirse ekip planı hazırlayacak.",
            "Karar verdik ama vazgeçtik.", "Dosyayı göndersek iyi olur.",
            "Eğer anlaşabilirsek göndereceğiz.", "Şu an bir karar yok, bunu görüşelim.",
            "Karar: Henüz belli değil.", "İşi yapacağız demedim.", "Sunumu yapacak mısınız",
            "Karar: Tanıtım toplantısı konusunda karar verilememiştir.",
            "Karar: " + "detaylı olarak değerlendirilen " * 48 + "taslak onaylanmadı.",
            "Taslağı onayladık diye bir karar alınmadı, konuyu ayrıca görüşeceğiz.",
        ):
            with self.subTest(sentence=sentence):
                full = generate("full", "- **07:02 · Sistem** " + sentence)
                self.assertIn("Açık bir karar ifadesi bulunamadı.", full)
                self.assertNotIn("- [ ]", full)
                self.assertIn(sentence, full)

    def test_explicit_delivery_and_indirect_needs(self):
        raw = ("Mina denetimleri gerçekleştirecek. Başvuruları birlikte toplayacağız. "
               "Kapsamı küçültme kararımızı koruyoruz. Hangi ölçütün uygun olduğunu görmek istiyoruz.")
        full = generate("full", raw)
        self.assertEqual(full.count("- [ ] "), 2)
        self.assertNotIn("## Sorular", full)
        self.assertIn("## Kararlar\n\n- Kapsamı küçültme kararımızı koruyoruz.", full)
        self.assertIn("hangi ölçütün", full.lower())
        for row in ("Belki birlikte toplayacağız.", "Mina gerçekleştirecek mi?",
                    "Henüz kararımızı koruyoruz demedik.", "Ali bu işi gerçekleştirmeyecek.",
                    "Tasarımı iptal etme kararımızı koruyoruz mu?"):
            self.assertNotIn("## Kararlar", generate("full", row))
            self.assertNotIn("[ ]", generate("full", row))

    def test_brief_signals_omitted_items(self):
        raw = " ".join(f"Örnek {i} için sonuç bekliyoruz." for i in range(9))
        self.assertIn("seçilmiş cümlelerden", generate("brief", raw))
        self.assertNotIn("seçilmiş cümlelerden", generate("full", raw))

    def test_positive(self):
        for sentence in ("Tasarım onaylandı.", "Bütçeyi onayladık.", "Karar: B seçeneği.",
                         "İKİNCİ PLANA KARAR VERDİK.", "Yayını erteleme kararı alındı."):
            with self.subTest(sentence=sentence):
                self.assertIn("## Kararlar\n\n- " + sentence, generate("full", sentence))
        for sentence in ("Elif teklifi hazırlayacak.", "Çizimler tamamlanacak.",
                         "Ayşe sunumu teslim edecek.", "Mert dosyayı güncelleyecek.",
                         "Ben müşteriyi arayacağım.", "Bunu ben üstleniyorum."):
            with self.subTest(sentence=sentence):
                self.assertIn("- [ ] " + sentence, generate("full", sentence))

    def test_facts_and_warning_boundaries(self):
        raw = """- **00:02 · Mikrofon** Taslak çizimleri perşembe hazırlayacağım.
- **00:05 · Sistem** Ses kontrolü gerekli · Yeniden çözümlendi · Biz de onayladık.
- **00:09 · Sistem** Ses kontrolü gerekli · Ekin sözleşmeyi imzalayacak.
- **00:12 · Mikrofon** Son tarih henüz kesinleşmedi."""
        for mode in ("brief", "full"):
            note = generate(mode, raw)
            self.assertEqual(note.count("- [ ]"), 1)
            self.assertIn("işaretlenen 2 bölümü", note)
            self.assertNotRegex(note, "00:|onayladık|Ekin|## Kararlar")
            self.assertIn("kesinleşmedi", note)
        self.assertEqual(generate("verbatim", raw), "## Tam döküm\n\n" + raw)

    def test_long_transcript(self):
        speech = ("Dr. Deniz 3. toplantıda saat 12.45 için " +
                  "uzun bir değerlendirme " * 90 + "yapmayı önerdi.")
        rows = "\n".join(f"- **{n:02d}:02 · Sistem** {speech}" for n in range(120))
        full = generate("full", rows)
        self.assertEqual(full.count(speech), 120)
        brief = generate("brief", rows)
        self.assertLess(len(brief.split()), 100)
        self.assertIn("…", brief)
        self.assertIn("yapmayı önerdi.", brief)
        self.assertNotIn("**119:02 · Sistem**", full)

    def test_assigned_inquiry_across_fragments(self):
        raw = """- **00:04 · Mikrofon** Suna
- **00:05 · Mikrofon** tasarımın nasıl sadeleşeceğini
- **00:08 · Mikrofon** araştıracak.
- **00:10 · Sistem** Ali hangi rengin uygun olduğunu sorgulayacak.
- **00:14 · Sistem** İlk test ne zaman?"""
        self.assertEqual(generate("verbatim", raw), "## Tam döküm\n\n" + raw)
        for mode in ("brief", "full"):
            view = generate(mode, raw)
            self.assertIn("- [ ] Suna tasarımın nasıl sadeleşeceğini araştıracak.", view)
            self.assertIn("- [ ] Ali hangi rengin uygun olduğunu sorgulayacak.", view)
            self.assertIn("## Sorular\n\n- İlk test ne zaman?", view)
            self.assertNotRegex(view, r"00:|Mikrofon|Sistem")

    def test_uncertain_and_direct_questions(self):
        for x in ("Kim araştıracak", "Suna sorgulayacak mı", "Hangi ekip araştıracak?",
                  "Belki Ada araştıracak.", "Ece bunu araştırmayacak.", "Suna nasıl inceleyecek?",
                  "Eda sorgulayacak dedi.", "Araştırılabilir."):
            self.assertNotIn("- [ ]", generate("full", x))

    def test_preserve_fragment_boundaries(self):
        for x in ("- **00:35 · Mikrofon** raporu hazırlayacak.",
                  "- **00:06 · Sistem** raporu hazırlayacak.",
                  "- **00:06 · Mikrofon** Ses kontrolü gerekli · Planı onayladık.\n"
                  "- **00:07 · Mikrofon** raporu hazırlayacak.",
                  "- **00:06 · Mikrofon** Duru raporu hazırlayacak."):
            v = generate("full", "- **00:04 · Mikrofon** Suna\n" + x)
            self.assertNotIn("[ ] Suna", v)
            self.assertNotIn("Planı onayladık", v)

    def test_manual_and_empty(self):
        for mode in ("brief", "full", "verbatim"):
            self.assertIn("Konuşma algılanmadı.", generate(mode, ""))
        manual = generate("full", "_Konuşma algılanmadı._", "İlk not\n- İkinci not")
        self.assertIn("## Kişisel notlar\n\n- İlk not\n- İkinci not", manual)
        self.assertNotIn("Konuşma algılanmadı.", manual)
        with self.assertRaises(ValueError):
            generate("other", SAMPLE)


if __name__ == "__main__":
    unittest.main()

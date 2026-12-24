"""Synthetic correction cases, no audio, settings or network access."""
import unittest

from vocabulary import merge, suggestions


def row(text, time="00:05", source="Mikrofon"):
    return f"- **{time} · {source}** {text}"


class VocabularyTests(unittest.TestCase):
    def test_saved_markdown_and_turkish_suffix(self):
        raw = row("git hab üzerinden öbsi diyan ile")
        note = "# Deneme\n## Notlar\n" + row("Python") + "\n## Transkript\n"
        note += row("GitHub’dan üzerinden Obsidian'ı ile")
        self.assertEqual(suggestions(raw, note, ""), ["GitHub", "Obsidian"])

    def test_product_phrase_and_case(self):
        self.assertEqual(suggestions(row("VJ Studio Code"), row("Visual Studio Code"), ""),
                         ["Visual Studio Code"])
        self.assertEqual(suggestions(row("asana flow"), row("AsanaFlow"), ""), ["AsanaFlow"])
        self.assertEqual(suggestions(row("ey pi ay"), row("API"), ""), ["API"])
        self.assertEqual(suggestions(row("proses"), row("process"), ""), ["process"])
        self.assertEqual(suggestions(row("yazlım"), row("Yazılım"), ""), ["Yazılım"])

    def test_time_source_and_duplicate_rows(self):
        raw = row("nosyon")
        for note in [row("Notion", "00:06"), row("Notion", source="Sistem"),
                     "## Kararlar\n" + row("Notion"), row("Notion") + "\n" + row("Figma")]:
            self.assertEqual(suggestions(raw, note, ""), [])
        self.assertEqual(suggestions(raw + "\n" + raw, row("Notion"), ""), [])

    def test_ignore_additions_ordinary_words_and_sensitive_rows(self):
        self.assertEqual(suggestions(row("Bugün deneme"), row("Bugün GitHub deneme"), ""), [])
        self.assertEqual(suggestions(row("Sabha"), row("Sabah"), ""), [])
        for value in ("sifre GitHub", "GitHub.zip", "GitHub@example.org", "00000000000 API",
                      "GitHub https://test.invalid", "GitHub 000 111 222", "GitHub/API",
                      "GitHub_Old", "GitHub 3210", "C:\\GitHub"):
            self.assertEqual(suggestions(row("örnek"), row(value), ""), [])

    def test_no_repeat_or_known_terms(self):
        original = row("deyta") + "\n" + row("dataa", "00:08")
        revised = row("data") + "\n" + row("Data", "00:08")
        self.assertEqual(suggestions(original, revised, ""), ["data"])
        self.assertEqual(suggestions(original, revised, "DATA"), [])
        self.assertEqual(suggestions(row("yazlım"), row("Yazılım"), "YAZILIM"), [])

    def test_suggestion_cap(self):
        raw = "\n".join(row("eski", f"00:0{i}") for i in range(8))
        edited = "\n".join(row(w, f"00:0{i}") for i, w in enumerate(
            ["API", "SQL", "CRM", "CAD", "AWS", "LLM", "UI", "UX"]))
        self.assertEqual(len(suggestions(raw, edited, "")), 5)

    def test_merge_priority_dedup_and_length(self):
        self.assertEqual(merge("Obsidian, Figma, github", ["GitHub", "Kod"]), "Kod, GitHub, Obsidian, Figma")
        self.assertEqual(merge("YAZILIM; İZLEME", ["Yazılım", "izleme"]), "izleme, Yazılım")
        self.assertEqual(merge("", ["", "123", "a@example.com", "A"*49, "C++", "C#"]), "C#, C++")
        result = merge("", ["Demo" + str(i) for i in range(32)])
        self.assertEqual(len(result.split(", ")), 20)
        self.assertTrue(result.startswith("Demo31, Demo30"))
        self.assertLessEqual(len(merge("", ["Demo"*9 + str(i) for i in range(20)])), 238)


if __name__ == "__main__":
    unittest.main(verbosity=2)

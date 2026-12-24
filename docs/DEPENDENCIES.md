# Bağımlılıklar

25 Aralık 2026 tarihinde Windows x64 ve CPython 3.13 için kontrol edildi. [Kurulum dosyası](../requirements.txt) her paketin test edilen wheel dosyasının SHA-256 değerini sabitler. Tablodaki bağlantılar PyPI sürüm kayıtlarına gider. Lisanslar paket beyanlarıdır. Bir paketin içindeki diğer kitaplıklar farklı koşullar taşıyabilir.

| Paket | Sürüm | Lisans beyanı |
| --- | --- | --- |
| [anyio](https://pypi.org/project/anyio/4.16.0/) | 4.16.0 | MIT |
| [av](https://pypi.org/project/av/16.0.1/) | 16.0.1 | BSD-3-Clause |
| [click](https://pypi.org/project/click/8.5.1/) | 8.5.1 | BSD-3-Clause |
| [colorama](https://pypi.org/project/colorama/0.4.6/) | 0.4.6 | BSD-3-Clause |
| [ctranslate2](https://pypi.org/project/ctranslate2/4.9.4/) | 4.9.4 | MIT |
| [faster-whisper](https://pypi.org/project/faster-whisper/1.2.1/) | 1.2.1 | MIT |
| [filelock](https://pypi.org/project/filelock/4.7.0/) | 4.7.0 | MIT |
| [flatbuffers](https://pypi.org/project/flatbuffers/26.12.11/) | 26.12.11 | Apache-2.0 |
| [fsspec](https://pypi.org/project/fsspec/2026.9.0/) | 2026.9.0 | BSD-3-Clause |
| [h11](https://pypi.org/project/h11/0.16.0/) | 0.16.0 | MIT |
| [hf-xet](https://pypi.org/project/hf-xet/1.8.2/) | 1.8.2 | Apache-2.0 |
| [httpcore2](https://pypi.org/project/httpcore2/2.18.2/) | 2.18.2 | BSD-3-Clause |
| [httpx2](https://pypi.org/project/httpx2/2.18.2/) | 2.18.2 | BSD-3-Clause |
| [huggingface_hub](https://pypi.org/project/huggingface_hub/2.8.0/) | 2.8.0 | Apache-2.0 |
| [idna](https://pypi.org/project/idna/3.22/) | 3.22 | BSD-3-Clause |
| [numpy](https://pypi.org/project/numpy/2.5.5/) | 2.5.5 | BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0 |
| [onnxruntime](https://pypi.org/project/onnxruntime/1.32.0/) | 1.32.0 | MIT |
| [packaging](https://pypi.org/project/packaging/26.4/) | 26.4 | Apache-2.0 OR BSD-2-Clause |
| [protobuf](https://pypi.org/project/protobuf/7.37.1/) | 7.37.1 | BSD-3-Clause |
| [PyAudioWPatch](https://pypi.org/project/PyAudioWPatch/0.2.12.9/) | 0.2.12.9 | Apache-2.0 |
| [PySide6_Essentials](https://pypi.org/project/PySide6_Essentials/6.11.3/) | 6.11.3 | LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only |
| [PyYAML](https://pypi.org/project/PyYAML/6.0.5/) | 6.0.5 | MIT |
| [shiboken6](https://pypi.org/project/shiboken6/6.11.3/) | 6.11.3 | LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only |
| [tokenizers](https://pypi.org/project/tokenizers/0.23.3/) | 0.23.3 | Apache-2.0 |
| [tqdm](https://pypi.org/project/tqdm/4.70.2/) | 4.70.2 | MPL-2.0 AND MIT |
| [truststore](https://pypi.org/project/truststore/0.10.5/) | 0.10.5 | MIT |
| [typing_extensions](https://pypi.org/project/typing_extensions/4.16.0/) | 4.16.0 | PSF-2.0 |

## Bileşenler ve kapsam

- Arayüz ve PDF üretimi PySide6 Essentials ve Shiboken6 kullanır. [Qt'nin açık kaynak koşullarını](https://www.qt.io/development/open-source-lgpl-obligations) incele. Özellikle Qt ikililerini dağıtmak, lisans metinleri, karşılık gelen kaynak, kullanıcının kütüphaneleri değiştirebilmesi ve bildirimler açısından ek yükümlülükler doğurabilir.
- [PyAV](https://pypi.org/project/av/16.0.1/) bağlayıcısının lisansı ile [FFmpeg](https://ffmpeg.org/legal.html) derlemesinin lisansı ayrı değerlendirilir. Test edilen Windows wheel içindeki yedi FFmpeg kitaplığı çalışma zamanında “LGPL version 3 or later” bildirdi. Diğer platform ve sürümler için ayrıca kontrol gerekir.
- Ses girişi PyAudioWPatch, yerel tanıma faster-whisper, CTranslate2 ve ONNX Runtime üzerinden çalışır. Ağ ve Hub kitaplıklarından bazıları dolaylı bağımlılıktır. Ses çözümleme için önceden kurulan model kullanılır.
- [colorama](https://github.com/tartley/colorama/blob/0.4.6/LICENSE.txt) ve [tokenizers](https://github.com/huggingface/tokenizers/blob/v0.23.3/LICENSE) için paket sınıflandırmasına ek olarak üst projenin lisans dosyasına bak.
- Model ağırlıkları Python bağımlılıklarından ayrı kurulur. Model kaynakları, tasarım referansları ve diğer atıflar [kaynaklar belgesindedir](../THIRD_PARTY.md).

Bu kaynak paketi Python paketlerini, modelleri veya çalıştırılabilir dağıtımı içermez. Kendi dağıtımında her bileşenin lisansını ve birlikte gelen bildirimleri ayrıca kontrol et.

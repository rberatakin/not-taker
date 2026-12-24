# Kaynaklar ve teşekkürler

## Fikir ve tasarım

- Mikrofon etkinliği uyarısını öneren ve erken sürümlerdeki ses tanıma hatalarını bildiren kişilere teşekkürler. [Notion AI Meeting Notes](https://www.notion.com/help/how-to-use-notion-notetaker) masaüstü etkileşimi için referans oldu. Buradaki uyarı Windows Core Audio ile uygulandı.
- [Obsidian’ın Markdown dosya düzeni](https://help.obsidian.md/Files+and+folders/How+Obsidian+stores+data) not şablonu ve düzenleme deneyimine ilham verdi. Obsidian eklentisi gerekmez.
- Geçmiş görünümünü sade tutarken [Apple Human Interface Guidelines, Sidebars](https://developer.apple.com/design/human-interface-guidelines/sidebars) ve bildirim alanı için [Qt System Tray örneği](https://doc.qt.io/qt-6/qtwidgets-desktop-systray-example.html) incelendi. Aygıt listesi için [PortAudio başlangıç belgeleri](https://portaudio.com/docs/v19-doxydocs/initializing_portaudio.html), boş ses paketleri için [Microsoft WASAPI GetBuffer](https://learn.microsoft.com/en-us/windows/win32/api/audioclient/nf-audioclient-iaudiocaptureclient-getbuffer) referans alındı.
- Word çıktısı [ECMA-376 Office Open XML](https://ecma-international.org/publications-and-standards/standards/ecma-376/) biçiminde, Python standart kitaplığıyla oluşturulur.
- Yerleşim ve çizgi simgeleri proje için oluşturuldu. Depodaki görseller uygulamanın kurgusal verilerle alınan ekran görüntüleridir. Üçüncü taraf arayüz görselleri ve marka dosyaları dağıtılmaz. Bu proje anılan markaların ürünü değildir.
- Uygulama, testler ve belgeler ChatGPT ve Codex desteğiyle geliştirildi.

## Ses ve konuşma

| Proje veya kaynak | Katkı ve lisans |
| --- | --- |
| [Microsoft Core Audio](https://learn.microsoft.com/en-us/windows/win32/api/audiopolicy/nf-audiopolicy-iaudiosessionmanager2-getsessionenumerator) ve [WASAPI loopback](https://learn.microsoft.com/en-us/windows/win32/coreaudio/loopback-recording) | Ses oturumlarını sorgulamak ve seçili çıkışı yakalamak için Windows belgeleri |
| [PyAudioWPatch · s0d3s](https://github.com/s0d3s/PyAudioWPatch) | WASAPI loopback desteği, [Apache-2.0](https://github.com/s0d3s/PyAudioWPatch/blob/master/LICENSE.txt) |
| [PyAudio · Hubert Pham](https://people.csail.mit.edu/hubert/pyaudio/) ve [PortAudio · Ross Bencina, Phil Burk ve katkıda bulunanlar](https://portaudio.com/license.html) | Ses altyapısı, MIT |
| [OpenAI Whisper large-v3-turbo](https://huggingface.co/openai/whisper-large-v3-turbo) ve [Mobius Labs CTranslate2 dönüştürmesi](https://huggingface.co/mobiuslabsgmbh/faster-whisper-large-v3-turbo/tree/0a363e9161cbc7ed1431c9597a8ceaf0c4f78fcf) | İsteğe bağlı yerel konuşma modeli. Model kartları MIT. Ağırlıklar bu depoda yok. |
| [NVIDIA cuBLAS](https://pypi.org/project/nvidia-cublas-cu12/12.9.1.4/) ve [cuDNN](https://pypi.org/project/nvidia-cudnn-cu12/9.10.2.21/) | İsteğe bağlı GPU desteği. NVIDIA özel lisansları geçerli. [CUDA](https://docs.nvidia.com/cuda/eula/index.html) ve [cuDNN](https://docs.nvidia.com/deeplearning/cudnn/latest/reference/eula.html) koşullarına ve paketlerdeki lisanslara bak. NVIDIA ikili dosyaları dağıtılmaz. |
| [OpenAI Whisper](https://github.com/openai/whisper) | Çok dilli konuşma tanıma modeli, MIT |
| [SYSTRAN faster-whisper](https://github.com/SYSTRAN/faster-whisper) | Yerel çözümleme, MIT. Dönüştürülmüş modeller [Base](https://huggingface.co/Systran/faster-whisper-base/tree/ebe41f70d5b6dfa9166e2c581c45c9c0cfc57b66) ve [Small](https://huggingface.co/Systran/faster-whisper-small/tree/536b0662742c02347bc0e980a01041f333bce120) |
| [OpenNMT CTranslate2](https://github.com/OpenNMT/CTranslate2/blob/v4.9.4/LICENSE) | CPU üzerinde INT8 çıkarım, MIT |
| [Silero VAD](https://github.com/snakers4/silero-vad) ve [Microsoft ONNX Runtime](https://github.com/microsoft/onnxruntime) | Konuşma etkinliği algılama, MIT |
| [SYSTRAN test verisi](https://github.com/SYSTRAN/faster-whisper/tree/v1.2.1/tests/data) | İngilizce tanıma için kullanılan jfk.flac örneği. Otomatik indirilmez. İsteğe bağlı test öncesinde SHA-256 ile doğrulanır. Kaynak paketinde yer almaz. |

## Uygulama ve araçlar

- [Python Software Foundation](https://docs.python.org/3/license.html) ve Python katkıcıları. Python lisansı PSF-2.0.
- [Qt Project, Qt for Python ve Shiboken](https://doc.qt.io/qtforpython-6/licenses.html). Kurulu PySide6 Essentials paketinin lisans seçenekleri LGPL-3.0-only, GPL-2.0-only veya GPL-3.0-only. Bu kaynak paketi Qt ikili dosyalarını içermez.
- [NumPy](https://pypi.org/project/numpy/2.5.5/) ses verisini işler ve birden fazla lisans beyan eder. [PyAV](https://pypi.org/project/av/16.0.1/) BSD-3-Clause kapsamındadır. [FFmpeg](https://ffmpeg.org/legal.html) lisansı derlemeye göre değişebilir. [Sürüm ve lisans tablosuna](docs/DEPENDENCIES.md) bak.
- Kurulumda kullanılan doğrudan ve dolaylı paket sürümleri [requirements.txt](requirements.txt) içinde. Her paket kendi lisansına tabidir. Yüklü dağıtımların lisanslarını sanal ortamdaki ilgili `.dist-info` dizinlerinde inceleyebilirsin.

Bu liste bir atıf ve kaynak dökümüdür. Hazır EXE, model veya kitaplık içeren bir paket dağıtılacaksa önce ilgili sürümlerin lisans metinleri, bildirimleri ve yeniden dağıtım koşulları ayrıca incelenmelidir.

## Not oluşturma ve dışa aktarma

- PDF düzeni ve çizim için [Qt QPdfWriter](https://doc.qt.io/qt-6/qpdfwriter.html) ve [QTextLayout](https://doc.qt.io/qt-6/qtextlayout.html).
- Yerel geçmiş için Python [sqlite3](https://docs.python.org/3/library/sqlite3.html) ve [SQLite](https://www.sqlite.org/copyright.html).
- Üç çıktı türünün seçimi ve Türkçe cümle sınıflandırması bu proje için yazıldı. Özet bölümü üretken model kullanmaz.
- Geliştirme sırasında yalnız örnek belgeleri kontrol etmek için [pypdfium2](https://github.com/pypdfium2-team/pypdfium2) ve Microsoft Word kullanıldı. Son kullanıcı için bu araçlar gerekmez.

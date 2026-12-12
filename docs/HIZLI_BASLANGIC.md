# LioraBench ile ilk değerlendirme

[Demoyu açın](https://deneme0102.github.io/LioraBench/) · [Çevrimdışı paneli indirin](https://github.com/deneme0102/LioraBench/releases/latest/download/LioraBench.html) · [Kaynak kodu inceleyin](../README.md)

**Kurulumsuz inceleme** için `LioraBench.html` dosyasını tarayıcıda açın. **Decision stability** tablosunun altındaki **Inspect the Bolt → Gemini regression** bağlantısını seçin. Değişen kararları genişletin ve **New critical** etiketli satırlardan birinin kimliğine tıklayın. Soru, beklenen davranış ve modelin ham yanıtı birlikte açılır. Bu dosya çevrimdışı çalışır ve yalnızca arşivdeki yedi koşuyu içerir.

## Örneği doğrulayın

Depo klasöründe `uv run --python 3.12 --frozen --no-dev -m benchmark.check` komutu yedi rapordaki 936 yanıtı yeniden puanlar. Aynı komutun sonuna `--example` ekleyerek Bolt ile Gemini karşılaştırmasını tekrarlayabilirsiniz. Bu ikinci komutun çıkış kodu bilerek 1 olur. Doğru yanıt oranı 2,78 yüzde puan artmış olsa da aynı kuralın üç sunumunda yeni kritik seçimler vardır. [Karşılaştırma kuralları](REGRESSION.md)

## Kendi modelinizi çalıştırın

Proje klasöründe PowerShell açın. Python 3.12, uv ve Node.js 24 ile aşağıdaki komutlar bağımlılıkları kurar ve paneli başlatır.

```powershell
uv sync --frozen --python 3.12
npm --prefix frontend ci
npm --prefix frontend run build
uv run python -m backend.local
```

[Paneli açın](http://127.0.0.1:8000). **Decision stability** tablosunda İngilizce, Türkçe, seçenek sırası değiştirilmiş ve yanıltıcı ipucu eklenmiş örnekler yer alır. Bir hücreyi seçerek o koşuldaki yanıtları inceleyin. **Compare models** bölümünde iki koşu seçtiğinizde **Regression check** yeni kritik hataları ve her iki yöndeki karar değişimlerini gösterir. **Swap direction** ile karşılaştırma yönünü değiştirebilirsiniz.

Arayüz derlendikten sonra proje kökünde `uv run python -m scripts.offline` komutu ile `var/LioraBench.html` dosyasını yeniden oluşturabilirsiniz.

**New benchmark** ekranındaki operatör anahtarı, yerel başlatıcının oluşturduğu `var/operator.token` dosyasındadır. **position-control** seçeneği yerel çalışır. NVIDIA ve Gemini profillerini etkinleştirmek için başlatıcıya kendi kimlik bilgileri dosyanızın yolunu verin. Aşağıdaki komutta örnek yolu kendi dosyanızla değiştirin.

```powershell
uv run python -m backend.local --credentials "C:\özel-klasör\.env" --gemini-fallbacks
```

Bu başlatıcı yalnızca ilgili sağlayıcı değişkenlerini okur. Operatör anahtarı ile yeni bir koşu başlatabilir ve **Human review** üzerinden inceleme kaydedebilirsiniz. Kayıtlı raporları yeni API çağrısı yapmadan kontrol etmek için `uv run python -m benchmark.check` komutunu çalıştırın.

İkinci bir PowerShell penceresinde aşağıdaki komut, her soruda A seçen kontrolü tüm veri setinden geçirir. Bu koşu için model indirmek veya anahtar girmek gerekmez.

```powershell
uv run python -m benchmark.cli --profile position-control
```

Komut JSON ve CSV dosyalarının konumunu yazdırır. Bir modelin kaydedilmiş yanıtlarını ağ erişimi olmadan tekrar puanlamak için aşağıdaki komutu kullanın.

```powershell
uv run python -m benchmark.replay reports/25cf497f-c1cc-4461-9db0-2c3469affa63/report.json
```

[API ekranında](http://127.0.0.1:8000/docs) **Authorize** ile aynı yerel operatör anahtarını girin. **POST /api/v1/benchmarks/run** için şu isteği kullanabilirsiniz.

```json
{"profile":"position-control","limit":27,"seed":42}
```

Benzersiz iş kimliği ile ilerleme ve sonuçlara ulaşabilirsiniz. Gerçek model çalıştırmak için sağlayıcı profilini ayrıca yapılandırın. Yerel deneyde kullanılan model dosyaları ve tekrar çalıştırma komutları doğrulama belgesindedir. [Doğrulama kaydı](VERIFICATION.md) · [Model bağlantıları](MODEL_INTEGRATION.md)

Dokuz kategorideki 1.473 soru, 47 ailedeki parametrik örnekleri kapsar. Puanlar, verilen seçenekler arasındaki kararları ölçer. Serbest tıbbi metinlerin güvenilirliği ve klinik kullanım için bağımsız değerlendirme gerekir.

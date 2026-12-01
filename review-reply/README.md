# ReplyKit — landing page ve bekleme listesi

Google yorumlarına yapay zekâ ile cevap yazan aracın **talep testi** sayfası. Hedef pazar Amerika olduğu için sayfa İngilizce.

## Amaç
Kod yazmadan önce talebi ölçmek: **2–4 haftada 20+ kayıt** gelirse MVP'ye geçilir.

## Bekleme listesi formunu bağlama
Form şu an hiçbir yere göndermiyor. Göndermesi için:
1. [Formspree](https://formspree.io) üzerinde ücretsiz bir form oluştur ve endpoint URL'sini al (`https://formspree.io/f/xxxx`).
2. `index.html` içindeki `const FORM_ENDPOINT = "";` satırına bu URL'yi yaz.

## Yayınlama (ücretsiz)
- **Netlify Drop:** `review-reply` klasörünü https://app.netlify.com/drop adresine sürükle.
- **GitHub Pages / Vercel / Cloudflare Pages:** bu klasörü kök dizin olarak seç.

## Trafik getirme fikirleri
- Google Maps'te 3–4★ ve çok sayıda cevapsız yorumu olan işletmeleri bul, sahiplerine kısa ve kişisel bir e-posta gönder ("23 cevapsız yorumunuz var, birine örnek cevabı ekte bıraktım").
- r/smallbusiness, r/restaurateur, r/sweatystartup gibi Reddit topluluklarında kurallara uyarak değer katan paylaşımlar yap.
- Yerel pazarlama ajanslarına "Agency" planını teklif et.

## Sonraki adım (MVP)
Google Business Profile API'si için erişim başvurusu (onay birkaç hafta sürebilir), yorumları çekme, Claude API ile cevap taslağı üretme ve e-postayla tek tıkla onay.

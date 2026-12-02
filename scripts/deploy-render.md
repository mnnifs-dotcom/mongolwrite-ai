# Render free дээр байршуулах

Fly.io-ийн `performance-1x` (4GB) 24/7 ажиллаж байсан тул төлбөр их гарч байсан.
Тэр app-ыг **устгасан**. Одоо үнэгүй [Render](https://render.com) ашиглана.

## 1. Blueprint үүсгэх

1. https://dashboard.render.com → **New** → **Blueprint**
2. GitHub repo: `mnnifs-dotcom/mongolwrite-ai`
3. Branch: `cursor/render-free-hosting-d906` (эсвэл `master` руу merge хийсний дараа)
4. `render.yaml` олдвол Apply дар

## 2. Secrets (Environment)

Render service → Environment дээр дараахыг нэм:

- `ADMIN_USERNAME` / `ADMIN_PASSWORD`
- `GOOGLE_CLIENT_ID`
- `CHIMEGE_API_TOKEN` (хэрэв яриа→бичвэр хэрэгтэй)
- QPay: `QPAY_CLIENT_ID`, `QPAY_CLIENT_SECRET`, `QPAY_INVOICE_CODE`, `QPAY_BASE_URL`
- `QPAY_CALLBACK_URL` = `https://<таны-render-host>/api/v1/billing/qpay/callback`

## 3. Домэйн `mongolwrite.com`

1. Render → Settings → Custom Domains → `mongolwrite.com` + `www`
2. DNS (Cloudflare/registrar) дээр Render-ийн заасан **CNAME** эсвэл **A** бич
3. Хуучин Fly IP/CNAME-ийг устга

## Анхаарах

- Free plan: idle үед sleep хийнэ — эхний нээлт ~30–60 сек удаан байж болно
- Free дээр persistent disk байхгүй: restart хийхэд админ толь/хэрэглэгчийн JSON устаж болно
- Redis шаардлагагүй (код Redisгүйгээр ажиллана)

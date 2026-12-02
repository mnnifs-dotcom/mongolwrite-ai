# Үнэгүй hosting — Render Free (мөнгө төлөхгүй)

Fly.io-ийн үнэтэй VM устгасан. Render дээр **Free** plan сонговол төлбөр гардаггүй.

## Чухал

- Дээрх **Upgrade** товч **ДАРХИЙ** — энэ бол төлбөртэй workspace.
- Төлбөрийн карт **бүү холбо**. Карт холбоогүй бол хязгаар хэтэрвэл зүгээр л suspend хийнэ, мөнгө нэхэхгүй.
- Compute plan = **Free** (0.1 CPU / 512 MB). Starter/Standard биш.

## Алхам (Blueprint биш — шууд Web Service)

1. https://dashboard.render.com → **New** → **Web Service** (Blueprint биш ч болно)
2. GitHub: `mnnifs-dotcom/mongolwrite-ai` → **Connect**
3. Тохиргоо:
   - **Name:** `mongolwrite-ai`
   - **Language / Runtime:** Docker
   - **Branch:** `cursor/render-free-hosting-d906`
   - **Region:** Singapore (эсвэл ойр)
   - **Instance type / Plan:** **Free** ← энд л сонго
4. **Create Web Service**
5. Environment (optional, дараа нь нэмж болно):
   - `ADMIN_USERNAME`, `ADMIN_PASSWORD`
   - `GOOGLE_CLIENT_ID`
   - QPay / Chimege шаардлагатай бол нэм

Deploy дууссаны дараа `https://mongolwrite-ai.onrender.com` гэх мэт хаяг гарна.

## Домэйн

Settings → Custom Domains → `mongolwrite.com`  
DNS-ийг Render-ийн CNAME руу соли (хуучин Fly бичлэгүүдийг устга).

## Free-ийн хязгаар (мөнгө биш)

- 15 мин idle → sleep (эхний нээлт ~1 мин удаан)
- Сард ~750 цаг free
- Persistent disk байхгүй (restart хийхэд зарим файл устаж болно)

Хэрэв «Add payment method» гэж гарвал → **Cancel / Skip**. Карт нэмэх хэрэггүй.

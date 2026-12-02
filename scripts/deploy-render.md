# Hosting (би өөрөө Fly дээр асаасан)

Render мөнгө нэхдэг / карт шаарддаг тул ашиглаагүй.

## Одоо ажиллаж байгаа

- App: **shared-cpu-1x / 2GB** + **auto-stop** (idle үед унтарна → төлбөр бараг 0)
- URL: https://mongolwrite-ai.fly.dev/
- **performance-1x биш** — өмнөх үнэтэй VM биш

## mongolwrite.com DNS (чиний талд 1 мөр)

Домэйн хуучин IP (`66.241.124.152`) руу зааж байна. Шинэ:

```
A  mongolwrite.com      → 66.241.125.191
A  www.mongolwrite.com   → 66.241.125.191
```

(эсвэл Fly-ийн заасан CNAME). Дараа нь SSL автоматаар батална.

Dedicated IPv6 **ашиглаагүй** (төлбөртэй).

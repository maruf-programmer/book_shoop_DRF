# Ziyo Library

Django REST Framework asosida token autentifikatsiya va permissions bilan yozilgan kitob sotish hamda ijaraga berish tizimi.

## Imkoniyatlar

- Token orqali register, login va foydalanuvchi profili
- Kitoblar: kategoriya, janr, muallif, yil, narx, ijara narxi, reyting, cover
- Admin-only kitob/kategoriya/janr/muallif qo'shish va o'zgartirish
- Login qilgan foydalanuvchi uchun like, izoh, savatcha va checkout
- Ijara kuni tanlash, Click/plastik/naqd to'lov usuli
- Ijara daftari: kim olgani, kitob bo'yicha qidirish, topshirilgan sana, oqildi/oqilmadi holati
- Alohida frontend: `frontend/index.html`, `frontend/styles.css`, `frontend/app.js`

## Ishga tushirish

```powershell
python manage.py migrate
python manage.py seed_library
python manage.py runserver
```

Brauzerda:

```text
http://127.0.0.1:8000/
```

API manzillari:

```text
POST /api/auth/register/
POST /api/auth/login/
GET  /api/books/
POST /api/books/{id}/like/
GET/POST /api/books/{id}/comments/
GET/POST /api/cart/
POST /api/orders/checkout/
GET  /api/loans/?borrower=username&book=kitob
POST /api/loans/{id}/return_book/
```

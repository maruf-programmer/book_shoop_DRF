from django.core.management.base import BaseCommand
from django.utils.text import slugify

from library.models import Author, Book, Category, Genre


class Command(BaseCommand):
    help = "Kutubxona uchun demo kitoblar, mualliflar, kategoriyalar va janrlarni yaratadi."

    def handle(self, *args, **options):
        categories = {
            "Bestseller": "Eng ko'p o'qilayotgan va tavsiya qilinadigan kitoblar.",
            "Biznes": "Tadbirkorlik, moliya va shaxsiy samaradorlik.",
            "Badiiy adabiyot": "Romanlar, hikoyalar va zamonaviy adabiyot.",
            "Dasturlash": "Texnologiya, web va backend yo'nalishidagi kitoblar.",
        }
        genres = ["Roman", "Motivatsiya", "Tarixiy", "Texnologiya", "Sarguzasht", "Psixologiya"]

        category_objs = {
            name: Category.objects.get_or_create(
                slug=slugify(name),
                defaults={"name": name, "description": description},
            )[0]
            for name, description in categories.items()
        }
        genre_objs = {
            name: Genre.objects.get_or_create(slug=slugify(name), defaults={"name": name})[0]
            for name in genres
        }

        books = [
            {
                "title": "O'tkan kunlar",
                "author": ("Abdulla Qodiriy", "O'zbekiston", 1894),
                "category": "Badiiy adabiyot",
                "genres": ["Roman", "Tarixiy"],
                "year": 1926,
                "price": 64000,
                "rent": 12000,
                "featured": True,
                "cover": "https://images.unsplash.com/photo-1544947950-fa07a98d237f?auto=format&fit=crop&w=900&q=80",
                "description": "O'zbek roman maktabining yorqin namunasi, sevgi, jamiyat va qadriyatlar haqida chuqur asar.",
            },
            {
                "title": "Atomic Habits",
                "author": ("James Clear", "AQSh", 1986),
                "category": "Bestseller",
                "genres": ["Motivatsiya", "Psixologiya"],
                "year": 2018,
                "price": 119000,
                "rent": 18000,
                "featured": True,
                "cover": "https://images.unsplash.com/photo-1512820790803-83ca734da794?auto=format&fit=crop&w=900&q=80",
                "description": "Kichik odatlar orqali katta natijalarga erishish haqida amaliy qo'llanma.",
            },
            {
                "title": "Clean Code",
                "author": ("Robert C. Martin", "AQSh", 1952),
                "category": "Dasturlash",
                "genres": ["Texnologiya"],
                "year": 2008,
                "price": 178000,
                "rent": 28000,
                "featured": True,
                "cover": "https://images.unsplash.com/photo-1515879218367-8466d910aaa4?auto=format&fit=crop&w=900&q=80",
                "description": "Toza, tushunarli va professional kod yozish tamoyillari.",
            },
            {
                "title": "Boy ota, kambag'al ota",
                "author": ("Robert Kiyosaki", "AQSh", 1947),
                "category": "Biznes",
                "genres": ["Motivatsiya", "Psixologiya"],
                "year": 1997,
                "price": 89000,
                "rent": 15000,
                "featured": False,
                "cover": "https://images.unsplash.com/photo-1524995997946-a1c2e315a42f?auto=format&fit=crop&w=900&q=80",
                "description": "Pul, aktivlar va moliyaviy fikrlash haqida mashhur kitob.",
            },
            {
                "title": "Alkimyogar",
                "author": ("Paulo Coelho", "Braziliya", 1947),
                "category": "Badiiy adabiyot",
                "genres": ["Roman", "Sarguzasht"],
                "year": 1988,
                "price": 76000,
                "rent": 14000,
                "featured": False,
                "cover": "https://images.unsplash.com/photo-1495446815901-a7297e633e8d?auto=format&fit=crop&w=900&q=80",
                "description": "Orzu, taqdir va ichki ovozga ergashish haqida ilhomlantiruvchi roman.",
            },
            {
                "title": "Django for APIs",
                "author": ("William S. Vincent", "AQSh", 1980),
                "category": "Dasturlash",
                "genres": ["Texnologiya"],
                "year": 2022,
                "price": 149000,
                "rent": 25000,
                "featured": False,
                "cover": "https://images.unsplash.com/photo-1532012197267-da84d127e765?auto=format&fit=crop&w=900&q=80",
                "description": "Django REST Framework bilan professional API yaratish bo'yicha amaliy yo'l xaritasi.",
            },
        ]

        for item in books:
            author_name, country, birth_year = item["author"]
            author, _ = Author.objects.get_or_create(
                full_name=author_name,
                defaults={"country": country, "birth_year": birth_year},
            )
            book, _ = Book.objects.update_or_create(
                slug=slugify(item["title"]),
                defaults={
                    "title": item["title"],
                    "author": author,
                    "category": category_objs[item["category"]],
                    "published_year": item["year"],
                    "pages": 320,
                    "description": item["description"],
                    "cover_url": item["cover"],
                    "price": item["price"],
                    "rent_price": item["rent"],
                    "stock": 9,
                    "rating": 4.8,
                    "is_featured": item["featured"],
                },
            )
            book.genres.set([genre_objs[name] for name in item["genres"]])

        self.stdout.write(self.style.SUCCESS("Demo kutubxona ma'lumotlari tayyor."))

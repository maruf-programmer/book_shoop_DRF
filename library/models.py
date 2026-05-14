from django.conf import settings
from django.db import models


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class Category(models.Model):
    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=140, unique=True)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ['name']
        verbose_name_plural = 'Categories'

    def __str__(self):
        return self.name


class Genre(models.Model):
    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=140, unique=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class Author(models.Model):
    full_name = models.CharField(max_length=180)
    country = models.CharField(max_length=80, blank=True)
    birth_year = models.PositiveIntegerField(null=True, blank=True)
    bio = models.TextField(blank=True)

    class Meta:
        ordering = ['full_name']

    def __str__(self):
        return self.full_name


class Book(TimeStampedModel):
    class Status(models.TextChoices):
        AVAILABLE = 'available', 'Mavjud'
        RESERVED = 'reserved', 'Band'
        SOLD_OUT = 'sold_out', 'Tugagan'

    title = models.CharField(max_length=220)
    slug = models.SlugField(max_length=240, unique=True)
    author = models.ForeignKey(Author, on_delete=models.PROTECT, related_name='books')
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name='books')
    genres = models.ManyToManyField(Genre, related_name='books', blank=True)
    published_year = models.PositiveIntegerField()
    pages = models.PositiveIntegerField(default=1)
    language = models.CharField(max_length=60, default="O'zbek")
    description = models.TextField()
    cover_url = models.URLField(blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    rent_price = models.DecimalField(max_digits=10, decimal_places=2)
    rent_days = models.PositiveIntegerField(default=14)
    stock = models.PositiveIntegerField(default=1)
    rating = models.DecimalField(max_digits=3, decimal_places=1, default=4.8)
    is_featured = models.BooleanField(default=False)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.AVAILABLE)

    class Meta:
        ordering = ['-is_featured', '-created_at']

    def __str__(self):
        return self.title


class Favorite(TimeStampedModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='favorites')
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name='favorites')

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['user', 'book'], name='unique_user_book_favorite')
        ]


class Comment(TimeStampedModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='comments')
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name='comments')
    text = models.TextField()
    rating = models.PositiveSmallIntegerField(default=5)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.user} - {self.book}'


class CartItem(TimeStampedModel):
    class Action(models.TextChoices):
        BUY = 'buy', 'Sotib olish'
        RENT = 'rent', 'Ijaraga olish'

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='cart_items')
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name='cart_items')
    action = models.CharField(max_length=10, choices=Action.choices, default=Action.BUY)
    quantity = models.PositiveIntegerField(default=1)
    rent_days = models.PositiveIntegerField(default=14)

    class Meta:
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(fields=['user', 'book', 'action'], name='unique_cart_book_action')
        ]

    @property
    def line_total(self):
        price = self.book.price if self.action == self.Action.BUY else self.book.rent_price
        if self.action == self.Action.RENT:
            periods = max(1, (self.rent_days + self.book.rent_days - 1) // self.book.rent_days)
            return price * self.quantity * periods
        return price * self.quantity


class Order(TimeStampedModel):
    class Status(models.TextChoices):
        NEW = 'new', 'Yangi'
        CONFIRMED = 'confirmed', 'Tasdiqlandi'
        COMPLETED = 'completed', 'Yakunlandi'

    class PaymentMethod(models.TextChoices):
        CASH = 'cash', 'Naqd'
        CLICK = 'click', 'Click'
        CARD = 'card', 'Plastik karta'

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='orders')
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.NEW)
    payment_method = models.CharField(max_length=20, choices=PaymentMethod.choices, default=PaymentMethod.CASH)
    note = models.CharField(max_length=255, blank=True)
    total = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    class Meta:
        ordering = ['-created_at']


class OrderItem(models.Model):
    class ReadStatus(models.TextChoices):
        READ = 'read', 'Oqildi'
        UNREAD = 'unread', 'Oqilmadi'

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    book = models.ForeignKey(Book, on_delete=models.PROTECT)
    action = models.CharField(max_length=10, choices=CartItem.Action.choices)
    quantity = models.PositiveIntegerField(default=1)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    rent_days = models.PositiveIntegerField(default=14)
    due_date = models.DateField(null=True, blank=True)
    returned_at = models.DateField(null=True, blank=True)
    read_status = models.CharField(max_length=10, choices=ReadStatus.choices, default=ReadStatus.UNREAD)
    is_returned = models.BooleanField(default=False)

    @property
    def line_total(self):
        if self.action == CartItem.Action.RENT:
            periods = max(1, (self.rent_days + self.book.rent_days - 1) // self.book.rent_days)
            return self.unit_price * self.quantity * periods
        return self.unit_price * self.quantity

# Create your models here.

from django.contrib import admin

from .models import Author, Book, CartItem, Category, Comment, Favorite, Genre, Order, OrderItem


@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ('title', 'author', 'category', 'published_year', 'price', 'rent_price', 'stock', 'status', 'is_featured')
    list_filter = ('category', 'genres', 'status', 'is_featured', 'published_year')
    search_fields = ('title', 'author__full_name', 'description')
    prepopulated_fields = {'slug': ('title',)}
    filter_horizontal = ('genres',)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    prepopulated_fields = {'slug': ('name',)}


@admin.register(Genre)
class GenreAdmin(admin.ModelAdmin):
    prepopulated_fields = {'slug': ('name',)}


admin.site.register(Author)
admin.site.register(Favorite)
admin.site.register(Comment)
admin.site.register(CartItem)


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'payment_method', 'status', 'total', 'created_at')
    list_filter = ('payment_method', 'status', 'created_at')
    search_fields = ('user__username', 'user__email', 'items__book__title')
    inlines = [OrderItemInline]

# Register your models here.

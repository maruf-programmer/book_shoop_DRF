from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from .models import Author, Book, CartItem, Category, Comment, Favorite, Genre, Order, OrderItem

User = get_user_model()


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, validators=[validate_password])

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'password']

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'is_staff']


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ['id', 'name', 'slug', 'description']


class GenreSerializer(serializers.ModelSerializer):
    class Meta:
        model = Genre
        fields = ['id', 'name', 'slug']


class AuthorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Author
        fields = ['id', 'full_name', 'country', 'birth_year', 'bio']


class CommentSerializer(serializers.ModelSerializer):
    user = serializers.StringRelatedField(read_only=True)

    class Meta:
        model = Comment
        fields = ['id', 'user', 'book', 'text', 'rating', 'created_at']
        read_only_fields = ['user']


class BookSerializer(serializers.ModelSerializer):
    author = AuthorSerializer(read_only=True)
    category = CategorySerializer(read_only=True)
    genres = GenreSerializer(many=True, read_only=True)
    author_id = serializers.PrimaryKeyRelatedField(queryset=Author.objects.all(), source='author', write_only=True)
    category_id = serializers.PrimaryKeyRelatedField(queryset=Category.objects.all(), source='category', write_only=True)
    genre_ids = serializers.PrimaryKeyRelatedField(queryset=Genre.objects.all(), many=True, source='genres', write_only=True, required=False)
    likes_count = serializers.IntegerField(source='favorites.count', read_only=True)
    comments_count = serializers.IntegerField(source='comments.count', read_only=True)
    is_liked = serializers.SerializerMethodField()

    class Meta:
        model = Book
        fields = [
            'id', 'title', 'slug', 'author', 'author_id', 'category', 'category_id', 'genres',
            'genre_ids', 'published_year', 'pages', 'language', 'description', 'cover_url',
            'price', 'rent_price', 'rent_days', 'stock', 'rating', 'is_featured', 'status',
            'likes_count', 'comments_count', 'is_liked', 'created_at',
        ]

    def get_is_liked(self, obj):
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return False
        return obj.favorites.filter(user=request.user).exists()


class FavoriteSerializer(serializers.ModelSerializer):
    book = BookSerializer(read_only=True)

    class Meta:
        model = Favorite
        fields = ['id', 'book', 'created_at']


class CartItemSerializer(serializers.ModelSerializer):
    book = BookSerializer(read_only=True)
    book_id = serializers.PrimaryKeyRelatedField(queryset=Book.objects.all(), source='book', write_only=True)
    line_total = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)

    class Meta:
        model = CartItem
        fields = ['id', 'book', 'book_id', 'action', 'quantity', 'rent_days', 'line_total', 'created_at']

    def validate_quantity(self, value):
        if value < 1:
            raise serializers.ValidationError('Soni kamida 1 bo‘lishi kerak.')
        return value

    def validate_rent_days(self, value):
        if value < 1:
            raise serializers.ValidationError('Ijara muddati kamida 1 kun bo‘lishi kerak.')
        return value


class OrderItemSerializer(serializers.ModelSerializer):
    book = BookSerializer(read_only=True)
    line_total = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    borrower = serializers.CharField(source='order.user.username', read_only=True)
    payment_method = serializers.CharField(source='order.payment_method', read_only=True)

    class Meta:
        model = OrderItem
        fields = [
            'id', 'book', 'borrower', 'payment_method', 'action', 'quantity', 'unit_price',
            'rent_days', 'due_date', 'returned_at', 'read_status', 'is_returned', 'line_total',
        ]


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    user = serializers.StringRelatedField(read_only=True)

    class Meta:
        model = Order
        fields = ['id', 'user', 'status', 'payment_method', 'note', 'total', 'items', 'created_at']

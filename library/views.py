from decimal import Decimal
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import mixins, permissions, status, viewsets
from rest_framework.authtoken.models import Token
from rest_framework.authtoken.views import ObtainAuthToken
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Author, Book, CartItem, Category, Comment, Favorite, Genre, Order, OrderItem
from .permissions import IsAdminOrReadOnly, IsOwnerOrAdmin
from .serializers import (
    AuthorSerializer,
    BookSerializer,
    CartItemSerializer,
    CategorySerializer,
    CommentSerializer,
    FavoriteSerializer,
    GenreSerializer,
    OrderSerializer,
    OrderItemSerializer,
    RegisterSerializer,
    UserSerializer,
)

User = get_user_model()


class RegisterView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        token, _ = Token.objects.get_or_create(user=user)
        return Response({'token': token.key, 'user': UserSerializer(user).data}, status=status.HTTP_201_CREATED)


class LoginView(ObtainAuthToken):
    permission_classes = [permissions.AllowAny]

    def post(self, request, *args, **kwargs):
        serializer = self.serializer_class(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data['user']
        token, _ = Token.objects.get_or_create(user=user)
        return Response({'token': token.key, 'user': UserSerializer(user).data})


class MeView(APIView):
    def get(self, request):
        return Response(UserSerializer(request.user).data)


class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [IsAdminOrReadOnly]
    search_fields = ['name', 'description']


class GenreViewSet(viewsets.ModelViewSet):
    queryset = Genre.objects.all()
    serializer_class = GenreSerializer
    permission_classes = [IsAdminOrReadOnly]
    search_fields = ['name']


class AuthorViewSet(viewsets.ModelViewSet):
    queryset = Author.objects.all()
    serializer_class = AuthorSerializer
    permission_classes = [IsAdminOrReadOnly]
    search_fields = ['full_name', 'country', 'bio']


class BookViewSet(viewsets.ModelViewSet):
    queryset = Book.objects.select_related('author', 'category').prefetch_related('genres', 'favorites', 'comments')
    serializer_class = BookSerializer
    permission_classes = [IsAdminOrReadOnly]
    search_fields = ['title', 'description', 'author__full_name', 'category__name', 'genres__name']
    ordering_fields = ['price', 'rent_price', 'published_year', 'rating', 'created_at']

    def get_queryset(self):
        queryset = super().get_queryset()
        category = self.request.query_params.get('category')
        genre = self.request.query_params.get('genre')
        year = self.request.query_params.get('year')
        featured = self.request.query_params.get('featured')
        if category:
            queryset = queryset.filter(category__slug=category)
        if genre:
            queryset = queryset.filter(genres__slug=genre)
        if year:
            queryset = queryset.filter(published_year=year)
        if featured in {'true', '1'}:
            queryset = queryset.filter(is_featured=True)
        return queryset.distinct()

    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAuthenticated])
    def like(self, request, pk=None):
        book = self.get_object()
        favorite, created = Favorite.objects.get_or_create(user=request.user, book=book)
        if not created:
            favorite.delete()
        return Response({'liked': created, 'likes_count': book.favorites.count()})

    @action(detail=True, methods=['get', 'post'], permission_classes=[permissions.IsAuthenticatedOrReadOnly])
    def comments(self, request, pk=None):
        book = self.get_object()
        if request.method == 'GET':
            serializer = CommentSerializer(book.comments.select_related('user'), many=True)
            return Response(serializer.data)
        serializer = CommentSerializer(data={**request.data, 'book': book.id})
        serializer.is_valid(raise_exception=True)
        serializer.save(user=request.user, book=book)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class CommentViewSet(viewsets.ModelViewSet):
    serializer_class = CommentSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly, IsOwnerOrAdmin]

    def get_queryset(self):
        return Comment.objects.select_related('user', 'book')

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class FavoriteViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    serializer_class = FavoriteSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Favorite.objects.filter(user=self.request.user).select_related('book', 'book__author', 'book__category')


class CartItemViewSet(viewsets.ModelViewSet):
    serializer_class = CartItemSerializer
    permission_classes = [permissions.IsAuthenticated, IsOwnerOrAdmin]

    def get_queryset(self):
        return CartItem.objects.filter(user=self.request.user).select_related('book', 'book__author', 'book__category')

    def perform_create(self, serializer):
        book = serializer.validated_data['book']
        action = serializer.validated_data.get('action', CartItem.Action.BUY)
        item, created = CartItem.objects.get_or_create(
            user=self.request.user,
            book=book,
            action=action,
            defaults={'quantity': serializer.validated_data.get('quantity', 1)},
        )
        if not created:
            item.quantity += serializer.validated_data.get('quantity', 1)
            item.rent_days = serializer.validated_data.get('rent_days', item.rent_days)
            item.save(update_fields=['quantity', 'rent_days', 'updated_at'])
        elif 'rent_days' in serializer.validated_data:
            item.rent_days = serializer.validated_data['rent_days']
            item.save(update_fields=['rent_days', 'updated_at'])
        serializer.instance = item

    @action(detail=False, methods=['delete'])
    def clear(self, request):
        self.get_queryset().delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class OrderViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    serializer_class = OrderSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        queryset = Order.objects.filter(user=self.request.user).prefetch_related('items', 'items__book')
        borrower = self.request.query_params.get('borrower')
        book = self.request.query_params.get('book')
        if borrower:
            queryset = queryset.filter(user__username__icontains=borrower)
        if book:
            queryset = queryset.filter(items__book__title__icontains=book)
        return queryset.distinct()

    @action(detail=False, methods=['post'])
    def checkout(self, request):
        cart_items = list(CartItem.objects.filter(user=request.user).select_related('book'))
        if not cart_items:
            return Response({'detail': 'Savatcha bo‘sh.'}, status=status.HTTP_400_BAD_REQUEST)

        total = Decimal('0')
        payment_method = request.data.get('payment_method', Order.PaymentMethod.CASH)
        order = Order.objects.create(user=request.user, note=request.data.get('note', ''), payment_method=payment_method)
        for item in cart_items:
            unit_price = item.book.price if item.action == CartItem.Action.BUY else item.book.rent_price
            total += item.line_total
            due_date = None
            if item.action == CartItem.Action.RENT:
                due_date = timezone.localdate() + timedelta(days=item.rent_days)
            OrderItem.objects.create(
                order=order,
                book=item.book,
                action=item.action,
                quantity=item.quantity,
                unit_price=unit_price,
                rent_days=item.rent_days,
                due_date=due_date,
            )
        order.total = total
        order.save(update_fields=['total'])
        CartItem.objects.filter(user=request.user).delete()
        return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)


class OrderItemViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    serializer_class = OrderItemSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        queryset = OrderItem.objects.filter(order__user=self.request.user).select_related(
            'order', 'order__user', 'book', 'book__author', 'book__category'
        ).prefetch_related('book__genres')
        borrower = self.request.query_params.get('borrower')
        book = self.request.query_params.get('book')
        returned = self.request.query_params.get('returned')
        if borrower:
            queryset = queryset.filter(order__user__username__icontains=borrower)
        if book:
            queryset = queryset.filter(book__title__icontains=book)
        if returned in {'true', '1'}:
            queryset = queryset.filter(is_returned=True)
        if returned in {'false', '0'}:
            queryset = queryset.filter(is_returned=False)
        return queryset.order_by('-order__created_at')

    @action(detail=True, methods=['post'])
    def return_book(self, request, pk=None):
        item = self.get_object()
        item.is_returned = True
        item.returned_at = request.data.get('returned_at') or timezone.localdate()
        item.read_status = request.data.get('read_status', OrderItem.ReadStatus.UNREAD)
        item.save(update_fields=['is_returned', 'returned_at', 'read_status'])
        return Response(OrderItemSerializer(item).data)

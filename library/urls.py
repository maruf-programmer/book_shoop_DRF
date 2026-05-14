from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    AuthorViewSet,
    BookViewSet,
    CartItemViewSet,
    CategoryViewSet,
    CommentViewSet,
    FavoriteViewSet,
    GenreViewSet,
    LoginView,
    MeView,
    OrderViewSet,
    OrderItemViewSet,
    RegisterView,
)

router = DefaultRouter()
router.register('categories', CategoryViewSet)
router.register('genres', GenreViewSet)
router.register('authors', AuthorViewSet)
router.register('books', BookViewSet)
router.register('comments', CommentViewSet, basename='comments')
router.register('favorites', FavoriteViewSet, basename='favorites')
router.register('cart', CartItemViewSet, basename='cart')
router.register('orders', OrderViewSet, basename='orders')
router.register('loans', OrderItemViewSet, basename='loans')

urlpatterns = [
    path('auth/register/', RegisterView.as_view(), name='register'),
    path('auth/login/', LoginView.as_view(), name='login'),
    path('auth/me/', MeView.as_view(), name='me'),
    path('', include(router.urls)),
]

from django.urls import path
from .views import (
    register, user_login, user_logout, contact,
    HomeNews, NewsByCategory, ViewNews,
    CreateNews, EditNews, DeleteNews,
    toggle_like, SearchResults,
)

urlpatterns = [
    path('register/', register, name='register'),
    path('login/', user_login, name='login'),
    path('logout/', user_logout, name='logout'),
    path('contact/', contact, name='contact'),

    path('', HomeNews.as_view(), name='home'),
    path('category/<int:category_id>/', NewsByCategory.as_view(), name='category'),
    path('news/<int:pk>/', ViewNews.as_view(), name='view_news'),

    path('news/add/', CreateNews.as_view(), name='add_news'),      
    path('news/<int:pk>/edit/', EditNews.as_view(), name='edit_news'),
    path('news/<int:pk>/delete/', DeleteNews.as_view(), name='delete_news'), 

    path('news/<int:pk>/like/', toggle_like, name='toggle_like'),
    path('search/', SearchResults.as_view(), name='search'),
]
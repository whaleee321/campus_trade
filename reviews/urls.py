from django.urls import path
from . import views

app_name = 'reviews'

urlpatterns = [
    path('create/<int:order_id>/', views.review_create_view, name='review_create'),
    path('user/<int:user_id>/', views.review_list_view, name='review_list'),
]

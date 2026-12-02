from django.urls import path
from . import views

app_name = 'orders'

urlpatterns = [
    path('', views.order_list_view, name='order_list'),
    path('create/', views.order_create_view, name='order_create'),
    path('<int:pk>/', views.order_detail_view, name='order_detail'),
    path('<int:pk>/status/', views.order_status_update_view, name='order_status_update'),
    path('<int:pk>/cancel/', views.order_cancel_view, name='order_cancel'),
]

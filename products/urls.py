from django.urls import path
from . import views

app_name = 'products'

urlpatterns = [
    path('', views.ProductListView.as_view(), name='product_list'),
    path('create/', views.product_create_view, name='product_create'),
    path('<int:pk>/', views.ProductDetailView.as_view(), name='product_detail'),
    path('<int:pk>/edit/', views.product_edit_view, name='product_edit'),
    path('<int:pk>/off-shelf/', views.product_off_shelf_view, name='product_off_shelf'),
    path('admin/review/', views.admin_review_list_view, name='admin_review_list'),
    path('admin/review/<int:pk>/', views.admin_review_detail_view, name='admin_review_detail'),
]

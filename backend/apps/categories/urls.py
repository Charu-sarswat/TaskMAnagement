from django.urls import path
from . import views

app_name = 'categories'

urlpatterns = [
    # Category CRUD operations
    path('', views.CategoryListView.as_view(), name='category-list'),
    path('<int:pk>/', views.CategoryDetailView.as_view(), name='category-detail'),
    
    # Category usage and statistics
    path('usage/', views.CategoryUsageView.as_view(), name='category-usage'),
    
    # AI category suggestions
    path('suggestions/', views.CategorySuggestionsView.as_view(), name='category-suggestions'),
    
    # Bulk operations
    path('bulk-action/', views.bulk_category_action, name='bulk-action'),
]






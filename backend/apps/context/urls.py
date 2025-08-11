from django.urls import path
from . import views

app_name = 'context'

urlpatterns = [
    # Context entry CRUD operations
    path('', views.ContextEntryListView.as_view(), name='context-list'),
    path('<int:pk>/', views.ContextEntryDetailView.as_view(), name='context-detail'),
    
    # Context analysis
    path('<int:pk>/analyze/', views.ContextAnalysisView.as_view(), name='context-analyze'),
    
    # Context summary and insights
    path('summary/', views.ContextSummaryView.as_view(), name='context-summary'),
    
    # Bulk operations
    path('bulk-process/', views.ContextBulkProcessView.as_view(), name='bulk-process'),
    path('bulk-action/', views.bulk_context_action, name='bulk-action'),
]






from django.urls import path
from . import views

app_name = 'tasks'

urlpatterns = [
    # Task CRUD operations
    path('', views.TaskListView.as_view(), name='task-list'),
    path('<int:pk>/', views.TaskDetailView.as_view(), name='task-detail'),
    
    # Task actions
    path('<int:pk>/action/', views.TaskActionView.as_view(), name='task-action'),
    path('<int:pk>/ai-suggestions/', views.TaskAISuggestionsView.as_view(), name='task-ai-suggestions'),
    
    # Task filtering and search
    path('filter/', views.TaskFilterView.as_view(), name='task-filter'),
    
    # Task statistics and analytics
    path('statistics/', views.TaskStatisticsView.as_view(), name='task-statistics'),
    path('recommendations/', views.TaskRecommendationsView.as_view(), name='task-recommendations'),
    
    # Bulk operations
    path('bulk-action/', views.bulk_task_action, name='bulk-task-action'),
]






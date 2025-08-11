from django.shortcuts import render
from django.db.models import Count, Avg, Q
from django.utils import timezone
from datetime import timedelta

from rest_framework import status, generics, permissions, filters
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.views import APIView
from django_filters.rest_framework import DjangoFilterBackend

from .models import Category
from .serializers import (
    CategorySerializer, CategoryCreateSerializer, CategoryUpdateSerializer, CategoryUsageSerializer
)
from ai_modules.ai_processor import AIProcessor


class CategoryListView(generics.ListCreateAPIView):
    """
    List all categories and create new ones
    """
    serializer_class = CategorySerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['name']
    ordering_fields = ['name', 'usage_frequency', 'created_at']
    ordering = ['-usage_frequency', 'name']

    def get_queryset(self):
        return Category.objects.all()

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return CategoryCreateSerializer
        return CategorySerializer


class CategoryDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    Retrieve, update, or delete a category
    """
    serializer_class = CategorySerializer
    permission_classes = [permissions.IsAuthenticated]
    queryset = Category.objects.all()


class CategoryUsageView(APIView):
    """
    Get category usage statistics
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user
        
        # Get categories with task counts for this user
        categories = Category.objects.annotate(
            task_count=Count('tasks', filter=Q(tasks__user=user)),
            completed_task_count=Count('tasks', filter=Q(tasks__user=user, tasks__status='completed')),
            pending_task_count=Count('tasks', filter=Q(tasks__user=user, tasks__status='pending'))
        ).order_by('-usage_frequency')
        
        # Calculate usage statistics
        total_tasks = sum(cat.task_count for cat in categories)
        
        category_stats = []
        for category in categories:
            if category.task_count > 0:
                completion_rate = (category.completed_task_count / category.task_count * 100)
            else:
                completion_rate = 0
                
            category_stats.append({
                'id': category.id,
                'name': category.name,
                'color': category.color,
                'color_class': category.get_color_class(),
                'usage_frequency': category.usage_frequency,
                'task_count': category.task_count,
                'completed_task_count': category.completed_task_count,
                'pending_task_count': category.pending_task_count,
                'completion_rate': round(completion_rate, 2),
                'usage_percentage': round((category.task_count / total_tasks * 100) if total_tasks > 0 else 0, 2)
            })
        
        return Response({
            'categories': category_stats,
            'total_categories': categories.count(),
            'total_tasks': total_tasks,
            'most_used_category': category_stats[0] if category_stats else None
        }, status=status.HTTP_200_OK)


class CategorySuggestionsView(APIView):
    """
    Get AI suggestions for task categories
    """
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        task_title = request.data.get('title', '')
        task_description = request.data.get('description', '')
        
        if not task_title:
            return Response({
                'error': 'Task title is required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        ai_processor = AIProcessor()
        suggestions = ai_processor.suggest_categories(task_title, task_description)
        
        # Get existing categories that match suggestions
        existing_categories = Category.objects.filter(name__icontains__in=suggestions)
        
        return Response({
            'suggestions': suggestions,
            'existing_categories': CategorySerializer(existing_categories, many=True).data
        }, status=status.HTTP_200_OK)


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def bulk_category_action(request):
    """
    Perform bulk actions on categories
    """
    category_ids = request.data.get('category_ids', [])
    action = request.data.get('action')
    
    if not category_ids or not action:
        return Response({
            'error': 'category_ids and action are required'
        }, status=status.HTTP_400_BAD_REQUEST)
    
    categories = Category.objects.filter(id__in=category_ids)
    
    if action == 'delete':
        # Check if categories have tasks
        categories_with_tasks = categories.filter(tasks__isnull=False).distinct()
        if categories_with_tasks.exists():
            return Response({
                'error': f'Cannot delete categories that have tasks: {", ".join([c.name for c in categories_with_tasks])}'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        categories.delete()
    elif action == 'merge':
        # Merge categories into the first one
        if len(category_ids) < 2:
            return Response({
                'error': 'At least 2 categories are required for merge'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        target_category = categories.first()
        categories_to_merge = categories.exclude(id=target_category.id)
        
        # Move all tasks to target category
        from apps.tasks.models import Task
        Task.objects.filter(category__in=categories_to_merge).update(category=target_category)
        
        # Delete merged categories
        categories_to_merge.delete()
        
        return Response({
            'message': f'Categories merged into {target_category.name}'
        }, status=status.HTTP_200_OK)
    
    return Response({
        'message': f'{categories.count()} categories {action}ed successfully'
    }, status=status.HTTP_200_OK)

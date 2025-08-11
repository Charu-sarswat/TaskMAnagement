from rest_framework import status, generics, permissions, filters
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.views import APIView
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Q, Count, Avg
from django.utils import timezone
from datetime import timedelta

from .models import Task
from .serializers import (
    TaskSerializer, TaskCreateSerializer, TaskUpdateSerializer, TaskDetailSerializer,
    TaskActionSerializer, TaskAISuggestionsSerializer, TaskFilterSerializer, TaskStatisticsSerializer
)
from ai_modules.ai_processor import AIProcessor


class TaskListView(generics.ListCreateAPIView):
    """
    List all tasks and create new tasks
    """
    serializer_class = TaskSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['status', 'priority', 'category']
    search_fields = ['title', 'description']
    ordering_fields = ['created_at', 'deadline', 'priority_score', 'title']
    ordering = ['-priority_score', '-created_at']

    def get_queryset(self):
        return Task.objects.filter(user=self.request.user)

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return TaskCreateSerializer
        return TaskSerializer

    def perform_create(self, serializer):
        task = serializer.save(user=self.request.user)
        
        # Get AI suggestions for the new task
        ai_processor = AIProcessor()
        ai_processor.prioritize_task(task, include_context=True)


class TaskDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    Retrieve, update, or delete a task
    """
    serializer_class = TaskDetailSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Task.objects.filter(user=self.request.user)


class TaskActionView(APIView):
    """
    Perform actions on tasks (start, complete, pause, resume)
    """
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        try:
            task = Task.objects.get(pk=pk, user=request.user)
        except Task.DoesNotExist:
            return Response({'error': 'Task not found'}, status=status.HTTP_404_NOT_FOUND)

        serializer = TaskActionSerializer(data=request.data, context={'task': task})
        if serializer.is_valid():
            action = serializer.validated_data['action']
            
            if action == 'start':
                task.start_task()
            elif action == 'complete':
                task.complete_task()
            elif action == 'pause':
                task.status = 'deferred'
                task.save()
            elif action == 'resume':
                task.status = 'pending'
                task.save()
            
            return Response({
                'message': f'Task {action}ed successfully',
                'task': TaskSerializer(task).data
            }, status=status.HTTP_200_OK)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class TaskAISuggestionsView(APIView):
    """
    Get AI suggestions for a task
    """
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        try:
            task = Task.objects.get(pk=pk, user=request.user)
        except Task.DoesNotExist:
            return Response({'error': 'Task not found'}, status=status.HTTP_404_NOT_FOUND)

        ai_processor = AIProcessor()
        suggestions = ai_processor.prioritize_task(task, include_context=True)
        
        return Response(suggestions, status=status.HTTP_200_OK)


class TaskFilterView(generics.ListAPIView):
    """
    Advanced task filtering
    """
    serializer_class = TaskSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        queryset = Task.objects.filter(user=self.request.user)
        
        # Status filter
        status_filter = self.request.query_params.get('status')
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        
        # Priority filter
        priority_filter = self.request.query_params.get('priority')
        if priority_filter:
            queryset = queryset.filter(priority=priority_filter)
        
        # Category filter
        category_filter = self.request.query_params.get('category')
        if category_filter:
            queryset = queryset.filter(category_id=category_filter)
        
        # Overdue filter
        overdue = self.request.query_params.get('overdue')
        if overdue == 'true':
            queryset = queryset.filter(
                deadline__lt=timezone.now(),
                status__in=['pending', 'in_progress']
            )
        
        # Date range filters
        deadline_from = self.request.query_params.get('deadline_from')
        if deadline_from:
            queryset = queryset.filter(deadline__gte=deadline_from)
        
        deadline_to = self.request.query_params.get('deadline_to')
        if deadline_to:
            queryset = queryset.filter(deadline__lte=deadline_to)
        
        # Tags filter
        tags = self.request.query_params.getlist('tags')
        if tags:
            for tag in tags:
                queryset = queryset.filter(tags__contains=[tag])
        
        return queryset


class TaskStatisticsView(APIView):
    """
    Get task statistics and analytics
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user
        tasks = Task.objects.filter(user=user)
        
        # Basic statistics
        total_tasks = tasks.count()
        completed_tasks = tasks.filter(status='completed').count()
        pending_tasks = tasks.filter(status='pending').count()
        overdue_tasks = tasks.filter(
            deadline__lt=timezone.now(),
            status__in=['pending', 'in_progress']
        ).count()
        
        # Completion rate
        completion_rate = (completed_tasks / total_tasks * 100) if total_tasks > 0 else 0
        
        # Tasks by status
        tasks_by_status = tasks.values('status').annotate(count=Count('id'))
        
        # Tasks by priority
        tasks_by_priority = tasks.values('priority').annotate(count=Count('id'))
        
        # Tasks by category
        tasks_by_category = tasks.values('category__name').annotate(count=Count('id'))
        
        # Average completion time
        completed_tasks_with_duration = tasks.filter(
            status='completed',
            actual_duration__isnull=False
        )
        avg_completion_time = completed_tasks_with_duration.aggregate(
            avg_time=Avg('actual_duration')
        )['avg_time']
        
        # Productivity score
        ai_processor = AIProcessor()
        productivity_score = ai_processor.analyze_user_patterns(user).get('productivity_score', 0.0)
        
        stats = {
            'total_tasks': total_tasks,
            'completed_tasks': completed_tasks,
            'pending_tasks': pending_tasks,
            'overdue_tasks': overdue_tasks,
            'completion_rate': round(completion_rate, 2),
            'overdue_rate': round((overdue_tasks / total_tasks * 100) if total_tasks > 0 else 0, 2),
            'tasks_by_status': list(tasks_by_status),
            'tasks_by_priority': list(tasks_by_priority),
            'tasks_by_category': list(tasks_by_category),
            'average_completion_time': round(avg_completion_time, 2) if avg_completion_time else None,
            'productivity_score': round(productivity_score, 2),
        }
        
        return Response(stats, status=status.HTTP_200_OK)


class TaskRecommendationsView(APIView):
    """
    Get AI-powered task recommendations
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        ai_processor = AIProcessor()
        recommendations = ai_processor.get_task_recommendations(request.user)
        
        return Response(recommendations, status=status.HTTP_200_OK)


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def bulk_task_action(request):
    """
    Perform bulk actions on tasks
    """
    task_ids = request.data.get('task_ids', [])
    action = request.data.get('action')
    
    if not task_ids or not action:
        return Response({
            'error': 'task_ids and action are required'
        }, status=status.HTTP_400_BAD_REQUEST)
    
    tasks = Task.objects.filter(id__in=task_ids, user=request.user)
    
    if action == 'complete':
        tasks.update(status='completed', completed_at=timezone.now())
    elif action == 'delete':
        tasks.delete()
    elif action == 'archive':
        tasks.update(status='cancelled')
    
    return Response({
        'message': f'{tasks.count()} tasks {action}ed successfully'
    }, status=status.HTTP_200_OK)

from rest_framework import serializers
from django.utils import timezone as django_timezone
from .models import Task
from apps.categories.serializers import CategorySerializer
from apps.context.serializers import ContextEntrySerializer


class TaskSerializer(serializers.ModelSerializer):
    """Basic serializer for Task model"""
    category = CategorySerializer(read_only=True)
    category_id = serializers.IntegerField(write_only=True, required=False, allow_null=True)
    priority_color = serializers.SerializerMethodField()
    status_color = serializers.SerializerMethodField()
    is_overdue = serializers.SerializerMethodField()
    days_until_deadline = serializers.SerializerMethodField()
    completion_percentage = serializers.SerializerMethodField()
    
    class Meta:
        model = Task
        fields = [
            'id', 'title', 'description', 'category', 'category_id', 'status', 'priority',
            'priority_score', 'priority_color', 'status_color', 'deadline', 'is_overdue',
            'days_until_deadline', 'estimated_duration', 'actual_duration', 'completion_percentage',
            'ai_suggestions', 'ai_enhanced_description', 'ai_recommended_deadline',
            'ai_recommended_priority', 'tags', 'notes', 'created_at', 'updated_at',
            'started_at', 'completed_at'
        ]
        read_only_fields = [
            'id', 'priority_score', 'priority_color', 'status_color', 'is_overdue',
            'days_until_deadline', 'completion_percentage', 'ai_suggestions',
            'ai_enhanced_description', 'ai_recommended_deadline', 'ai_recommended_priority',
            'created_at', 'updated_at', 'started_at', 'completed_at'
        ]
    
    def get_priority_color(self, obj):
        return obj.get_priority_color()
    
    def get_status_color(self, obj):
        return obj.get_status_color()
    
    def get_is_overdue(self, obj):
        return obj.is_overdue()
    
    def get_days_until_deadline(self, obj):
        return obj.get_days_until_deadline()
    
    def get_completion_percentage(self, obj):
        return obj.get_completion_percentage()


class TaskCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating new tasks"""
    category_id = serializers.IntegerField(required=False, allow_null=True)
    
    class Meta:
        model = Task
        fields = [
            'title', 'description', 'category_id', 'status', 'priority', 'deadline',
            'estimated_duration', 'parent_task', 'tags', 'notes'
        ]
    
    def validate_title(self, value):
        """Validate title is not empty"""
        if not value.strip():
            raise serializers.ValidationError("Title cannot be empty")
        return value.strip()
    
    def validate_deadline(self, value):
        """Validate deadline is in the future"""
        if value and value <= timezone.now():
            raise serializers.ValidationError("Deadline must be in the future")
        return value
    
    def validate_estimated_duration(self, value):
        """Validate estimated duration is positive"""
        if value and value <= 0:
            raise serializers.ValidationError("Estimated duration must be positive")
        return value
    
    def create(self, validated_data):
        """Create task and set user"""
        validated_data['user'] = self.context['request'].user
        return super().create(validated_data)


class TaskUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating tasks"""
    category_id = serializers.IntegerField(required=False, allow_null=True)
    
    class Meta:
        model = Task
        fields = [
            'title', 'description', 'category_id', 'status', 'priority', 'deadline',
            'estimated_duration', 'actual_duration', 'parent_task', 'tags', 'notes'
        ]
    
    def validate_title(self, value):
        """Validate title is not empty"""
        if not value.strip():
            raise serializers.ValidationError("Title cannot be empty")
        return value.strip()
    
    def validate_deadline(self, value):
        """Validate deadline is in the future"""
        if value and value <= timezone.now():
            raise serializers.ValidationError("Deadline must be in the future")
        return value
    
    def validate_estimated_duration(self, value):
        """Validate estimated duration is positive"""
        if value and value <= 0:
            raise serializers.ValidationError("Estimated duration must be positive")
        return value
    
    def validate_actual_duration(self, value):
        """Validate actual duration is positive"""
        if value and value <= 0:
            raise serializers.ValidationError("Actual duration must be positive")
        return value


class TaskDetailSerializer(serializers.ModelSerializer):
    """Detailed serializer for tasks with full context"""
    category = CategorySerializer(read_only=True)
    priority_color = serializers.SerializerMethodField()
    status_color = serializers.SerializerMethodField()
    is_overdue = serializers.SerializerMethodField()
    days_until_deadline = serializers.SerializerMethodField()
    completion_percentage = serializers.SerializerMethodField()
    subtasks_progress = serializers.SerializerMethodField()
    related_context_entries = ContextEntrySerializer(many=True, read_only=True)
    parent_task = TaskSerializer(read_only=True)
    related_tasks = TaskSerializer(many=True, read_only=True)
    
    class Meta:
        model = Task
        fields = [
            'id', 'title', 'description', 'category', 'status', 'priority',
            'priority_score', 'priority_color', 'status_color', 'deadline', 'is_overdue',
            'days_until_deadline', 'estimated_duration', 'actual_duration', 'completion_percentage',
            'ai_suggestions', 'ai_enhanced_description', 'ai_recommended_deadline',
            'ai_recommended_priority', 'parent_task', 'subtasks_progress', 'related_tasks',
            'related_context_entries', 'tags', 'attachments', 'notes', 'created_at', 'updated_at',
            'started_at', 'completed_at'
        ]
    
    def get_priority_color(self, obj):
        return obj.get_priority_color()
    
    def get_status_color(self, obj):
        return obj.get_status_color()
    
    def get_is_overdue(self, obj):
        return obj.is_overdue()
    
    def get_days_until_deadline(self, obj):
        return obj.get_days_until_deadline()
    
    def get_completion_percentage(self, obj):
        return obj.get_completion_percentage()
    
    def get_subtasks_progress(self, obj):
        return obj.get_subtasks_progress()


class TaskActionSerializer(serializers.Serializer):
    """Serializer for task actions"""
    action = serializers.ChoiceField(choices=['start', 'complete', 'pause', 'resume'])
    
    def validate_action(self, value):
        """Validate action is appropriate for current task status"""
        task = self.context.get('task')
        if not task:
            raise serializers.ValidationError("Task context is required")
        
        valid_actions = {
            'pending': ['start'],
            'in_progress': ['complete', 'pause'],
            'completed': [],
            'cancelled': [],
            'deferred': ['resume'],
        }
        
        if value not in valid_actions.get(task.status, []):
            raise serializers.ValidationError(f"Action '{value}' is not valid for task status '{task.status}'")
        
        return value


class TaskAISuggestionsSerializer(serializers.Serializer):
    """Serializer for AI task suggestions"""
    priority_score = serializers.FloatField()
    recommended_priority = serializers.CharField()
    deadline_suggestion = serializers.DateTimeField(allow_null=True)
    estimated_duration = serializers.IntegerField(allow_null=True)
    enhanced_description = serializers.CharField()
    suggestions = serializers.DictField()
    
    def validate_priority_score(self, value):
        """Validate priority score is between 0 and 1"""
        if not 0 <= value <= 1:
            raise serializers.ValidationError("Priority score must be between 0 and 1")
        return value
    
    def validate_recommended_priority(self, value):
        """Validate recommended priority is valid"""
        valid_priorities = [choice[0] for choice in Task.PRIORITY_CHOICES]
        if value not in valid_priorities:
            raise serializers.ValidationError(f"Invalid priority. Must be one of: {', '.join(valid_priorities)}")
        return value


class TaskFilterSerializer(serializers.Serializer):
    """Serializer for task filtering"""
    status = serializers.ChoiceField(choices=Task.STATUS_CHOICES, required=False)
    priority = serializers.ChoiceField(choices=Task.PRIORITY_CHOICES, required=False)
    category = serializers.IntegerField(required=False)
    search = serializers.CharField(required=False)
    overdue = serializers.BooleanField(required=False)
    deadline_from = serializers.DateTimeField(required=False)
    deadline_to = serializers.DateTimeField(required=False)
    created_from = serializers.DateTimeField(required=False)
    created_to = serializers.DateTimeField(required=False)
    tags = serializers.ListField(child=serializers.CharField(), required=False)
    has_subtasks = serializers.BooleanField(required=False)
    parent_task = serializers.IntegerField(required=False)


class TaskStatisticsSerializer(serializers.Serializer):
    """Serializer for task statistics"""
    total_tasks = serializers.IntegerField()
    completed_tasks = serializers.IntegerField()
    pending_tasks = serializers.IntegerField()
    overdue_tasks = serializers.IntegerField()
    completion_rate = serializers.FloatField()
    overdue_rate = serializers.FloatField()
    tasks_by_status = serializers.DictField()
    tasks_by_priority = serializers.DictField()
    tasks_by_category = serializers.DictField()
    average_completion_time = serializers.FloatField(allow_null=True)
    productivity_score = serializers.FloatField()

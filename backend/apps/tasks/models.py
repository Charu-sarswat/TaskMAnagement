from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone as django_timezone
from apps.categories.models import Category

User = get_user_model()


class Task(models.Model):
    """
    Main Task model with AI-powered features for smart task management
    """
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
        ('deferred', 'Deferred'),
    ]

    PRIORITY_CHOICES = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('urgent', 'Urgent'),
    ]

    # Basic Task Information
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='tasks')
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True, related_name='tasks')
    
    # Task Status and Priority
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES, default='medium')
    priority_score = models.DecimalField(
        max_digits=3, decimal_places=2, default=0.5,
        help_text='AI-calculated priority score from 0.0 to 1.0'
    )
    
    # Time Management
    deadline = models.DateTimeField(null=True, blank=True)
    estimated_duration = models.IntegerField(
        null=True, blank=True, help_text='Estimated duration in minutes'
    )
    actual_duration = models.IntegerField(
        null=True, blank=True, help_text='Actual time spent in minutes'
    )
    
    # AI Features
    ai_suggestions = models.JSONField(default=dict, blank=True, help_text='AI-generated suggestions and insights')
    ai_enhanced_description = models.TextField(blank=True, help_text='AI-enhanced task description')
    ai_recommended_deadline = models.DateTimeField(null=True, blank=True)
    ai_recommended_priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES, blank=True)
    
    # Task Relationships
    parent_task = models.ForeignKey(
        'self', on_delete=models.CASCADE, null=True, blank=True, 
        related_name='subtasks', help_text='Parent task if this is a subtask'
    )
    related_tasks = models.ManyToManyField(
        'self', blank=True, symmetrical=False, 
        help_text='Tasks that are related to this task'
    )
    
    # Context Integration
    context_entries = models.ManyToManyField(
        'context.ContextEntry', blank=True, 
        help_text='Context entries that influenced this task'
    )
    
    # Metadata
    tags = models.JSONField(default=list, blank=True, help_text='Task tags for categorization')
    attachments = models.JSONField(default=list, blank=True, help_text='File attachments metadata')
    notes = models.TextField(blank=True, help_text='Additional notes about the task')
    
    # Timestamps
    created_at = models.DateTimeField(default=django_timezone.now)
    updated_at = models.DateTimeField(auto_now=True)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-priority_score', '-created_at']
        indexes = [
            models.Index(fields=['user', 'status']),
            models.Index(fields=['user', 'priority']),
            models.Index(fields=['user', 'deadline']),
            models.Index(fields=['user', 'category']),
            models.Index(fields=['priority_score']),
            models.Index(fields=['created_at']),
        ]

    def __str__(self):
        return f"{self.user.username} - {self.title}"

    def save(self, *args, **kwargs):
        """Override save to update category usage frequency"""
        if self.pk:  # Task is being updated
            old_task = Task.objects.get(pk=self.pk)
            if old_task.category != self.category:
                if old_task.category:
                    old_task.category.usage_frequency = max(0, old_task.category.usage_frequency - 1)
                    old_task.category.save(update_fields=['usage_frequency'])
                if self.category:
                    self.category.increment_usage()
        else:  # New task
            if self.category:
                self.category.increment_usage()
        
        super().save(*args, **kwargs)

    def get_priority_color(self):
        """Get color class for priority display"""
        color_map = {
            'low': 'text-green-600',
            'medium': 'text-yellow-600',
            'high': 'text-orange-600',
            'urgent': 'text-red-600',
        }
        return color_map.get(self.priority, 'text-gray-600')

    def get_status_color(self):
        """Get color class for status display"""
        color_map = {
            'pending': 'text-yellow-600',
            'in_progress': 'text-blue-600',
            'completed': 'text-green-600',
            'cancelled': 'text-red-600',
            'deferred': 'text-gray-600',
        }
        return color_map.get(self.status, 'text-gray-600')

    def is_overdue(self):
        """Check if the task is overdue"""
        if self.deadline and self.status not in ['completed', 'cancelled']:
            return timezone.now() > self.deadline
        return False

    def get_days_until_deadline(self):
        """Get number of days until deadline"""
        if self.deadline:
            delta = self.deadline - timezone.now()
            return delta.days
        return None

    def get_completion_percentage(self):
        """Get completion percentage based on subtasks"""
        subtasks = self.subtasks.all()
        if not subtasks:
            return 100 if self.status == 'completed' else 0
        
        completed_subtasks = subtasks.filter(status='completed').count()
        return (completed_subtasks / subtasks.count()) * 100

    def start_task(self):
        """Mark task as started"""
        if self.status == 'pending':
            self.status = 'in_progress'
            self.started_at = timezone.now()
            self.save(update_fields=['status', 'started_at', 'updated_at'])

    def complete_task(self):
        """Mark task as completed"""
        self.status = 'completed'
        self.completed_at = timezone.now()
        if self.started_at and not self.actual_duration:
            duration = (self.completed_at - self.started_at).total_seconds() / 60
            self.actual_duration = int(duration)
        self.save(update_fields=['status', 'completed_at', 'actual_duration', 'updated_at'])

    def get_ai_insights(self):
        """Get AI-generated insights for this task"""
        return self.ai_suggestions.get('insights', {})

    def update_priority_score(self, new_score):
        """Update the AI-calculated priority score"""
        self.priority_score = max(0.0, min(1.0, float(new_score)))
        self.save(update_fields=['priority_score', 'updated_at'])

    def add_context_entry(self, context_entry):
        """Add a context entry that influenced this task"""
        self.context_entries.add(context_entry)

    def get_related_context_entries(self):
        """Get context entries that influenced this task"""
        return self.context_entries.all()

    def get_subtasks_progress(self):
        """Get progress information for subtasks"""
        subtasks = self.subtasks.all()
        if not subtasks:
            return {'total': 0, 'completed': 0, 'percentage': 0}
        
        completed = subtasks.filter(status='completed').count()
        return {
            'total': subtasks.count(),
            'completed': completed,
            'percentage': (completed / subtasks.count()) * 100
        }

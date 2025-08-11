from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone as django_timezone


class User(AbstractUser):
    """
    Custom User model extending Django's AbstractUser
    """
    email = models.EmailField(unique=True)
    bio = models.TextField(max_length=500, blank=True)
    avatar = models.ImageField(upload_to='avatars/', null=True, blank=True)
    timezone = models.CharField(max_length=50, default='UTC')
    preferences = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(default=django_timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'User'
        verbose_name_plural = 'Users'

    def __str__(self):
        return self.username

    @property
    def full_name(self):
        """Return the user's full name"""
        return f"{self.first_name} {self.last_name}".strip() or self.username

    def get_preference(self, key, default=None):
        """Get a user preference value"""
        return self.preferences.get(key, default)

    def set_preference(self, key, value):
        """Set a user preference value"""
        self.preferences[key] = value
        self.save(update_fields=['preferences', 'updated_at'])

    def get_task_count(self):
        """Get the total number of tasks for this user"""
        from apps.tasks.models import Task
        return Task.objects.filter(user=self).count()

    def get_completed_task_count(self):
        """Get the number of completed tasks for this user"""
        from apps.tasks.models import Task
        return Task.objects.filter(user=self, status='completed').count()

    def get_pending_task_count(self):
        """Get the number of pending tasks for this user"""
        from apps.tasks.models import Task
        return Task.objects.filter(user=self, status='pending').count()

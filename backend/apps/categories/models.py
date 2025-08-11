from django.db import models
from django.utils import timezone as django_timezone


class Category(models.Model):
    """
    Model for task categories with color coding and usage tracking
    """
    name = models.CharField(max_length=100, unique=True)
    color = models.CharField(max_length=7, default='#3B82F6', help_text='Hex color code')
    usage_frequency = models.IntegerField(default=0, help_text='Number of times this category has been used')
    created_at = models.DateTimeField(default=django_timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = 'Categories'
        ordering = ['-usage_frequency', 'name']

    def __str__(self):
        return self.name

    def increment_usage(self):
        """Increment the usage frequency of this category"""
        self.usage_frequency += 1
        self.save(update_fields=['usage_frequency', 'updated_at'])

    def get_color_class(self):
        """Return Tailwind CSS color class based on hex color"""
        color_map = {
            '#3B82F6': 'bg-blue-500',
            '#EF4444': 'bg-red-500',
            '#10B981': 'bg-green-500',
            '#F59E0B': 'bg-yellow-500',
            '#8B5CF6': 'bg-purple-500',
            '#F97316': 'bg-orange-500',
            '#06B6D4': 'bg-cyan-500',
            '#EC4899': 'bg-pink-500',
            '#6B7280': 'bg-gray-500',
            '#84CC16': 'bg-lime-500',
        }
        return color_map.get(self.color, 'bg-blue-500')

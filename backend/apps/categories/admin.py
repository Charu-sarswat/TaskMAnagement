from django.contrib import admin
from .models import Category


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'color', 'usage_frequency', 'task_count', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('name',)
    ordering = ('-usage_frequency', 'name')
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'color')
        }),
        ('Usage Statistics', {
            'fields': ('usage_frequency',),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    readonly_fields = ('created_at', 'updated_at', 'usage_frequency')
    
    def task_count(self, obj):
        return obj.tasks.count()
    task_count.short_description = 'Tasks Count'

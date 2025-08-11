from django.contrib import admin
from .models import Task


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ('title', 'user', 'status', 'priority', 'category', 'deadline', 'created_at')
    list_filter = ('status', 'priority', 'category', 'created_at', 'deadline')
    search_fields = ('title', 'description', 'user__username', 'user__email')
    ordering = ('-created_at',)
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('user', 'title', 'description', 'category', 'status', 'priority')
        }),
        ('Time Management', {
            'fields': ('deadline', 'estimated_duration', 'actual_duration', 'started_at', 'completed_at')
        }),
        ('AI Features', {
            'fields': ('priority_score', 'ai_suggestions', 'ai_enhanced_description', 
                      'ai_recommended_deadline', 'ai_recommended_priority'),
            'classes': ('collapse',)
        }),
        ('Relationships', {
            'fields': ('parent_task', 'related_tasks', 'context_entries'),
            'classes': ('collapse',)
        }),
        ('Metadata', {
            'fields': ('tags', 'attachments', 'notes'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    readonly_fields = ('created_at', 'updated_at', 'priority_score')
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('user', 'category', 'parent_task')

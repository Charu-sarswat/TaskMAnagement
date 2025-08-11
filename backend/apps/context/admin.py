from django.contrib import admin
from .models import ContextEntry


@admin.register(ContextEntry)
class ContextEntryAdmin(admin.ModelAdmin):
    list_display = ('user', 'source_type', 'content_preview', 'sentiment_score', 'urgency_score', 'is_processed', 'created_at')
    list_filter = ('source_type', 'is_processed', 'created_at', 'sentiment_score', 'urgency_score')
    search_fields = ('content', 'user__username', 'user__email')
    ordering = ('-created_at',)
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('user', 'content', 'source_type', 'source_metadata')
        }),
        ('AI Processing Results', {
            'fields': ('processed_insights', 'sentiment_score', 'keywords', 'urgency_score', 'topics'),
            'classes': ('collapse',)
        }),
        ('Processing Status', {
            'fields': ('is_processed', 'processing_error'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    readonly_fields = ('created_at', 'updated_at', 'sentiment_score', 'urgency_score', 'keywords', 'topics')
    
    def content_preview(self, obj):
        return obj.get_content_preview(50)
    content_preview.short_description = 'Content Preview'
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('user')

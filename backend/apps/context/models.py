from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone as django_timezone

User = get_user_model()


class ContextEntry(models.Model):
    """
    Model for storing daily context data (messages, emails, notes)
    with AI processing insights
    """
    SOURCE_CHOICES = [
        ('whatsapp', 'WhatsApp'),
        ('email', 'Email'),
        ('notes', 'Notes'),
        ('calendar', 'Calendar'),
        ('other', 'Other'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='context_entries')
    content = models.TextField(help_text='The actual content of the context entry')
    source_type = models.CharField(max_length=20, choices=SOURCE_CHOICES, default='notes')
    source_metadata = models.JSONField(default=dict, blank=True, help_text='Additional metadata about the source')
    
    # AI Processing Results
    processed_insights = models.JSONField(default=dict, blank=True, help_text='AI-generated insights from the content')
    sentiment_score = models.DecimalField(
        max_digits=3, decimal_places=2, null=True, blank=True,
        help_text='Sentiment score from -1 (negative) to 1 (positive)'
    )
    keywords = models.JSONField(default=list, blank=True, help_text='Extracted keywords from the content')
    urgency_score = models.DecimalField(
        max_digits=3, decimal_places=2, null=True, blank=True,
        help_text='Urgency score from 0 (low) to 1 (high)'
    )
    topics = models.JSONField(default=list, blank=True, help_text='Identified topics from the content')
    
    # Processing Status
    is_processed = models.BooleanField(default=False, help_text='Whether AI processing has been completed')
    processing_error = models.TextField(blank=True, help_text='Error message if AI processing failed')
    
    created_at = models.DateTimeField(default=django_timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = 'Context Entries'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'created_at']),
            models.Index(fields=['source_type', 'created_at']),
            models.Index(fields=['is_processed']),
        ]

    def __str__(self):
        return f"{self.user.username} - {self.source_type} - {self.created_at.strftime('%Y-%m-%d %H:%M')}"

    def get_content_preview(self, max_length=100):
        """Get a preview of the content"""
        if len(self.content) <= max_length:
            return self.content
        return self.content[:max_length] + '...'

    def get_sentiment_label(self):
        """Get a human-readable sentiment label"""
        if self.sentiment_score is None:
            return 'Neutral'
        elif self.sentiment_score >= 0.3:
            return 'Positive'
        elif self.sentiment_score <= -0.3:
            return 'Negative'
        else:
            return 'Neutral'

    def get_urgency_label(self):
        """Get a human-readable urgency label"""
        if self.urgency_score is None:
            return 'Unknown'
        elif self.urgency_score >= 0.7:
            return 'High'
        elif self.urgency_score >= 0.4:
            return 'Medium'
        else:
            return 'Low'

    def mark_as_processed(self, insights=None, error=None):
        """Mark the entry as processed with optional insights or error"""
        self.is_processed = True
        if insights:
            self.processed_insights = insights
        if error:
            self.processing_error = error
        self.save(update_fields=['is_processed', 'processed_insights', 'processing_error', 'updated_at'])

    def get_related_tasks(self):
        """Get tasks that might be related to this context entry"""
        from apps.tasks.models import Task
        # This is a placeholder for future implementation
        # Could use AI to find related tasks based on content similarity
        return Task.objects.none()

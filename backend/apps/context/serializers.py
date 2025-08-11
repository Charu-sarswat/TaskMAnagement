from rest_framework import serializers
from .models import ContextEntry


class ContextEntrySerializer(serializers.ModelSerializer):
    """Serializer for ContextEntry model"""
    sentiment_label = serializers.SerializerMethodField()
    urgency_label = serializers.SerializerMethodField()
    content_preview = serializers.SerializerMethodField()
    
    class Meta:
        model = ContextEntry
        fields = [
            'id', 'content', 'source_type', 'source_metadata', 'processed_insights',
            'sentiment_score', 'sentiment_label', 'keywords', 'urgency_score', 
            'urgency_label', 'topics', 'is_processed', 'processing_error',
            'content_preview', 'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'processed_insights', 'sentiment_score', 'keywords', 
            'urgency_score', 'topics', 'is_processed', 'processing_error',
            'sentiment_label', 'urgency_label', 'content_preview', 
            'created_at', 'updated_at'
        ]
    
    def get_sentiment_label(self, obj):
        return obj.get_sentiment_label()
    
    def get_urgency_label(self, obj):
        return obj.get_urgency_label()
    
    def get_content_preview(self, obj):
        return obj.get_content_preview()


class ContextEntryCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating new context entries"""
    
    class Meta:
        model = ContextEntry
        fields = ['content', 'source_type', 'source_metadata']
    
    def validate_content(self, value):
        """Validate content is not empty"""
        if not value.strip():
            raise serializers.ValidationError("Content cannot be empty")
        return value.strip()
    
    def validate_source_type(self, value):
        """Validate source type is valid"""
        valid_types = [choice[0] for choice in ContextEntry.SOURCE_CHOICES]
        if value not in valid_types:
            raise serializers.ValidationError(f"Invalid source type. Must be one of: {', '.join(valid_types)}")
        return value


class ContextEntryUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating context entries"""
    
    class Meta:
        model = ContextEntry
        fields = ['content', 'source_type', 'source_metadata']
    
    def validate_content(self, value):
        """Validate content is not empty"""
        if not value.strip():
            raise serializers.ValidationError("Content cannot be empty")
        return value.strip()
    
    def validate_source_type(self, value):
        """Validate source type is valid"""
        valid_types = [choice[0] for choice in ContextEntry.SOURCE_CHOICES]
        if value not in valid_types:
            raise serializers.ValidationError(f"Invalid source type. Must be one of: {', '.join(valid_types)}")
        return value


class ContextEntryDetailSerializer(serializers.ModelSerializer):
    """Detailed serializer for context entries with full insights"""
    sentiment_label = serializers.SerializerMethodField()
    urgency_label = serializers.SerializerMethodField()
    related_tasks_count = serializers.SerializerMethodField()
    
    class Meta:
        model = ContextEntry
        fields = [
            'id', 'content', 'source_type', 'source_metadata', 'processed_insights',
            'sentiment_score', 'sentiment_label', 'keywords', 'urgency_score', 
            'urgency_label', 'topics', 'is_processed', 'processing_error',
            'related_tasks_count', 'created_at', 'updated_at'
        ]
    
    def get_sentiment_label(self, obj):
        return obj.get_sentiment_label()
    
    def get_urgency_label(self, obj):
        return obj.get_urgency_label()
    
    def get_related_tasks_count(self, obj):
        return obj.get_related_tasks().count()


class ContextAnalysisSerializer(serializers.Serializer):
    """Serializer for AI context analysis results"""
    sentiment_score = serializers.FloatField()
    urgency_score = serializers.FloatField()
    keywords = serializers.ListField(child=serializers.CharField())
    topics = serializers.ListField(child=serializers.CharField())
    insights = serializers.DictField()
    
    def validate_sentiment_score(self, value):
        """Validate sentiment score is between -1 and 1"""
        if not -1 <= value <= 1:
            raise serializers.ValidationError("Sentiment score must be between -1 and 1")
        return value
    
    def validate_urgency_score(self, value):
        """Validate urgency score is between 0 and 1"""
        if not 0 <= value <= 1:
            raise serializers.ValidationError("Urgency score must be between 0 and 1")
        return value


class ContextSummarySerializer(serializers.Serializer):
    """Serializer for context summary statistics"""
    total_entries = serializers.IntegerField()
    entries_by_source = serializers.DictField()
    average_sentiment = serializers.FloatField()
    average_urgency = serializers.FloatField()
    top_keywords = serializers.ListField(child=serializers.CharField())
    top_topics = serializers.ListField(child=serializers.CharField())
    processing_status = serializers.DictField()






from django.shortcuts import render
from django.db.models import Count, Avg, Q
from django.utils import timezone
from datetime import timedelta

from rest_framework import status, generics, permissions, filters
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.views import APIView
from django_filters.rest_framework import DjangoFilterBackend

from .models import ContextEntry
from .serializers import (
    ContextEntrySerializer, ContextEntryCreateSerializer, ContextEntryUpdateSerializer,
    ContextEntryDetailSerializer, ContextAnalysisSerializer, ContextSummarySerializer
)
from ai_modules.ai_processor import AIProcessor


# Create your views here.

class ContextEntryListView(generics.ListCreateAPIView):
    """
    List all context entries and create new ones
    """
    serializer_class = ContextEntrySerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['source_type', 'is_processed']
    search_fields = ['content']
    ordering_fields = ['created_at', 'sentiment_score', 'urgency_score']
    ordering = ['-created_at']

    def get_queryset(self):
        return ContextEntry.objects.filter(user=self.request.user)

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return ContextEntryCreateSerializer
        return ContextEntrySerializer

    def perform_create(self, serializer):
        context_entry = serializer.save(user=self.request.user)
        
        # Process with AI
        ai_processor = AIProcessor()
        ai_processor.process_context_entry(context_entry)


class ContextEntryDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    Retrieve, update, or delete a context entry
    """
    serializer_class = ContextEntryDetailSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return ContextEntry.objects.filter(user=self.request.user)


class ContextAnalysisView(APIView):
    """
    Get AI analysis for a context entry
    """
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        try:
            context_entry = ContextEntry.objects.get(pk=pk, user=request.user)
        except ContextEntry.DoesNotExist:
            return Response({'error': 'Context entry not found'}, status=status.HTTP_404_NOT_FOUND)

        ai_processor = AIProcessor()
        success = ai_processor.process_context_entry(context_entry)
        
        if success:
            return Response({
                'message': 'Context analyzed successfully',
                'analysis': ContextAnalysisSerializer(context_entry).data
            }, status=status.HTTP_200_OK)
        else:
            return Response({
                'error': 'Failed to analyze context'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class ContextSummaryView(APIView):
    """
    Get context summary and insights
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user
        context_entries = ContextEntry.objects.filter(user=user)
        
        # Time period filter
        days = int(request.query_params.get('days', 7))
        start_date = timezone.now() - timedelta(days=days)
        context_entries = context_entries.filter(created_at__gte=start_date)
        
        # Basic statistics
        total_entries = context_entries.count()
        processed_entries = context_entries.filter(is_processed=True).count()
        
        # Source type distribution
        source_distribution = context_entries.values('source_type').annotate(count=Count('id'))
        
        # Sentiment analysis
        sentiment_stats = context_entries.filter(sentiment_score__isnull=False).aggregate(
            avg_sentiment=Avg('sentiment_score'),
            positive_count=Count('id', filter=Q(sentiment_score__gte=0.3)),
            negative_count=Count('id', filter=Q(sentiment_score__lte=-0.3)),
            neutral_count=Count('id', filter=Q(sentiment_score__gt=-0.3, sentiment_score__lt=0.3))
        )
        
        # Urgency analysis
        urgency_stats = context_entries.filter(urgency_score__isnull=False).aggregate(
            avg_urgency=Avg('urgency_score'),
            high_urgency_count=Count('id', filter=Q(urgency_score__gte=0.7)),
            medium_urgency_count=Count('id', filter=Q(urgency_score__gte=0.4, urgency_score__lt=0.7)),
            low_urgency_count=Count('id', filter=Q(urgency_score__lt=0.4))
        )
        
        # Top keywords
        all_keywords = []
        for entry in context_entries.filter(keywords__isnull=False):
            all_keywords.extend(entry.keywords)
        
        keyword_frequency = {}
        for keyword in all_keywords:
            keyword_frequency[keyword] = keyword_frequency.get(keyword, 0) + 1
        
        top_keywords = sorted(keyword_frequency.items(), key=lambda x: x[1], reverse=True)[:10]
        
        # Top topics
        all_topics = []
        for entry in context_entries.filter(topics__isnull=False):
            all_topics.extend(entry.topics)
        
        topic_frequency = {}
        for topic in all_topics:
            topic_frequency[topic] = topic_frequency.get(topic, 0) + 1
        
        top_topics = sorted(topic_frequency.items(), key=lambda x: x[1], reverse=True)[:10]
        
        summary = {
            'period_days': days,
            'total_entries': total_entries,
            'processed_entries': processed_entries,
            'processing_rate': round((processed_entries / total_entries * 100) if total_entries > 0 else 0, 2),
            'source_distribution': list(source_distribution),
            'sentiment_analysis': {
                'average_sentiment': round(sentiment_stats['avg_sentiment'], 3) if sentiment_stats['avg_sentiment'] else None,
                'positive_entries': sentiment_stats['positive_count'],
                'negative_entries': sentiment_stats['negative_count'],
                'neutral_entries': sentiment_stats['neutral_count'],
            },
            'urgency_analysis': {
                'average_urgency': round(urgency_stats['avg_urgency'], 3) if urgency_stats['avg_urgency'] else None,
                'high_urgency_entries': urgency_stats['high_urgency_count'],
                'medium_urgency_entries': urgency_stats['medium_urgency_count'],
                'low_urgency_entries': urgency_stats['low_urgency_count'],
            },
            'top_keywords': top_keywords,
            'top_topics': top_topics,
        }
        
        return Response(summary, status=status.HTTP_200_OK)


class ContextBulkProcessView(APIView):
    """
    Bulk process context entries with AI
    """
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        entry_ids = request.data.get('entry_ids', [])
        
        if not entry_ids:
            return Response({
                'error': 'entry_ids is required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        context_entries = ContextEntry.objects.filter(
            id__in=entry_ids,
            user=request.user,
            is_processed=False
        )
        
        ai_processor = AIProcessor()
        processed_count = 0
        
        for entry in context_entries:
            if ai_processor.process_context_entry(entry):
                processed_count += 1
        
        return Response({
            'message': f'{processed_count} entries processed successfully',
            'total_entries': context_entries.count(),
            'processed_count': processed_count
        }, status=status.HTTP_200_OK)


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def bulk_context_action(request):
    """
    Perform bulk actions on context entries
    """
    entry_ids = request.data.get('entry_ids', [])
    action = request.data.get('action')
    
    if not entry_ids or not action:
        return Response({
            'error': 'entry_ids and action are required'
        }, status=status.HTTP_400_BAD_REQUEST)
    
    context_entries = ContextEntry.objects.filter(id__in=entry_ids, user=request.user)
    
    if action == 'delete':
        context_entries.delete()
    elif action == 'reprocess':
        ai_processor = AIProcessor()
        for entry in context_entries:
            entry.is_processed = False
            entry.save()
            ai_processor.process_context_entry(entry)
    
    return Response({
        'message': f'{context_entries.count()} entries {action}ed successfully'
    }, status=status.HTTP_200_OK)

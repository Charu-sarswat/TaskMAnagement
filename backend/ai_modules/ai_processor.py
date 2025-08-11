import logging
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from django.utils import timezone as django_timezone
from django.conf import settings

from .lm_studio_client import LMStudioClient
from apps.tasks.models import Task
from apps.context.models import ContextEntry
from apps.categories.models import Category

logger = logging.getLogger(__name__)


class AIProcessor:
    """
    Main AI processor that orchestrates all AI operations for the Smart Todo application
    """
    
    def __init__(self):
        self.lm_client = LMStudioClient()
        self.ai_available = self.lm_client.is_available()
        
        if not self.ai_available:
            logger.warning("LM Studio is not available. AI features will be limited.")

    def process_context_entry(self, context_entry: ContextEntry) -> bool:
        """
        Process a context entry with AI analysis
        """
        try:
            if not self.ai_available:
                logger.warning("AI not available, skipping context processing")
                return False

            # Analyze context with AI
            analysis = self.lm_client.analyze_context(
                content=context_entry.content,
                source_type=context_entry.source_type
            )
            
            if analysis:
                # Update context entry with AI insights
                context_entry.sentiment_score = analysis.get('sentiment_score', 0.0)
                context_entry.urgency_score = analysis.get('urgency_score', 0.0)
                context_entry.keywords = analysis.get('keywords', [])
                context_entry.topics = analysis.get('topics', [])
                context_entry.processed_insights = analysis.get('insights', {})
                context_entry.is_processed = True
                context_entry.save()
                
                logger.info(f"Successfully processed context entry {context_entry.id}")
                return True
            else:
                context_entry.processing_error = "Failed to get AI analysis"
                context_entry.save()
                return False
                
        except Exception as e:
            logger.error(f"Error processing context entry {context_entry.id}: {e}")
            context_entry.processing_error = str(e)
            context_entry.save()
            return False

    def prioritize_task(self, task: Task, include_context: bool = True) -> Dict[str, Any]:
        """
        Prioritize a task using AI analysis
        """
        try:
            if not self.ai_available:
                return self._get_default_prioritization(task)

            # Prepare task data
            task_data = {
                'title': task.title,
                'description': task.description,
                'category': task.category.name if task.category else '',
                'priority': task.priority,
                'deadline': task.deadline.isoformat() if task.deadline else None,
            }

            # Get recent context if requested
            context_data = []
            if include_context:
                recent_context = ContextEntry.objects.filter(
                    user=task.user,
                    created_at__gte=django_timezone.now() - timedelta(days=7)
                ).order_by('-created_at')[:10]
                
                context_data = [
                    {
                        'source_type': entry.source_type,
                        'content': entry.content,
                        'sentiment_score': float(entry.sentiment_score) if entry.sentiment_score else 0.0,
                        'urgency_score': float(entry.urgency_score) if entry.urgency_score else 0.0,
                    }
                    for entry in recent_context
                ]

            # Get AI prioritization
            ai_result = self.lm_client.prioritize_task(task_data, context_data)
            
            if ai_result:
                # Update task with AI suggestions
                task.priority_score = ai_result.get('priority_score', 0.5)
                task.ai_recommended_priority = ai_result.get('recommended_priority', task.priority)
                
                # Parse deadline suggestion
                deadline_str = ai_result.get('deadline_suggestion')
                if deadline_str and deadline_str != 'null':
                    try:
                        task.ai_recommended_deadline = datetime.fromisoformat(deadline_str.replace('Z', '+00:00'))
                    except ValueError:
                        logger.warning(f"Invalid deadline format: {deadline_str}")

                # Update estimated duration
                estimated_duration = ai_result.get('estimated_duration')
                if estimated_duration:
                    task.estimated_duration = estimated_duration

                # Update AI suggestions
                task.ai_suggestions = {
                    'enhanced_description': ai_result.get('enhanced_description', ''),
                    'suggestions': ai_result.get('suggestions', {}),
                    'priority_factors': ai_result.get('suggestions', {}).get('urgency_factors', []),
                }

                task.save()
                
                return {
                    'success': True,
                    'priority_score': task.priority_score,
                    'recommended_priority': task.ai_recommended_priority,
                    'suggestions': task.ai_suggestions,
                }
            else:
                return self._get_default_prioritization(task)

        except Exception as e:
            logger.error(f"Error prioritizing task {task.id}: {e}")
            return self._get_default_prioritization(task)

    def suggest_categories(self, task_title: str, task_description: str) -> List[str]:
        """
        Suggest categories for a task
        """
        try:
            if not self.ai_available:
                return self._get_default_categories()

            suggestions = self.lm_client.suggest_categories(task_title, task_description)
            
            if suggestions:
                return suggestions
            else:
                return self._get_default_categories()

        except Exception as e:
            logger.error(f"Error suggesting categories: {e}")
            return self._get_default_categories()

    def enhance_task_description(self, task: Task) -> Optional[str]:
        """
        Enhance task description with context-aware details
        """
        try:
            if not self.ai_available:
                return task.description

            # Get recent context
            recent_context = ContextEntry.objects.filter(
                user=task.user,
                created_at__gte=django_timezone.now() - timedelta(days=3)
            ).order_by('-created_at')[:5]
            
            context_data = [
                {
                    'source_type': entry.source_type,
                    'content': entry.content,
                }
                for entry in recent_context
            ]

            enhanced_description = self.lm_client.enhance_task_description(
                title=task.title,
                description=task.description,
                context_data=context_data
            )
            
            if enhanced_description:
                task.ai_enhanced_description = enhanced_description
                task.save(update_fields=['ai_enhanced_description'])
                return enhanced_description
            else:
                return task.description

        except Exception as e:
            logger.error(f"Error enhancing task description: {e}")
            return task.description

    def get_task_recommendations(self, user) -> Dict[str, Any]:
        """
        Get AI-powered recommendations for a user
        """
        try:
            if not self.ai_available:
                return self._get_default_recommendations()

            # Get user's recent tasks
            recent_tasks = Task.objects.filter(
                user=user,
                created_at__gte=django_timezone.now() - timedelta(days=30)
            ).order_by('-created_at')[:20]
            
            task_data = [
                {
                    'id': task.id,
                    'title': task.title,
                    'status': task.status,
                    'priority': task.priority,
                    'deadline': task.deadline.isoformat() if task.deadline else None,
                }
                for task in recent_tasks
            ]

            # Get recent context
            recent_context = ContextEntry.objects.filter(
                user=user,
                created_at__gte=django_timezone.now() - timedelta(days=7)
            ).order_by('-created_at')[:10]
            
            context_data = [
                {
                    'source_type': entry.source_type,
                    'content': entry.content,
                }
                for entry in recent_context
            ]

            recommendations = self.lm_client.get_task_recommendations(task_data, context_data)
            
            if recommendations:
                return recommendations
            else:
                return self._get_default_recommendations()

        except Exception as e:
            logger.error(f"Error getting task recommendations: {e}")
            return self._get_default_recommendations()

    def analyze_user_patterns(self, user) -> Dict[str, Any]:
        """
        Analyze user's task and context patterns
        """
        try:
            # Get user's task statistics
            tasks = Task.objects.filter(user=user)
            context_entries = ContextEntry.objects.filter(user=user)
            
            # Calculate patterns
            total_tasks = tasks.count()
            completed_tasks = tasks.filter(status='completed').count()
            overdue_tasks = sum(1 for task in tasks if task.is_overdue())
            
            # Category usage
            category_usage = {}
            for task in tasks.filter(category__isnull=False):
                cat_name = task.category.name
                category_usage[cat_name] = category_usage.get(cat_name, 0) + 1
            
            # Priority distribution
            priority_distribution = {}
            for priority in ['low', 'medium', 'high', 'urgent']:
                priority_distribution[priority] = tasks.filter(priority=priority).count()
            
            # Context analysis
            context_by_source = {}
            for entry in context_entries:
                source = entry.source_type
                context_by_source[source] = context_by_source.get(source, 0) + 1
            
            return {
                'task_statistics': {
                    'total_tasks': total_tasks,
                    'completed_tasks': completed_tasks,
                    'completion_rate': (completed_tasks / total_tasks * 100) if total_tasks > 0 else 0,
                    'overdue_tasks': overdue_tasks,
                    'overdue_rate': (overdue_tasks / total_tasks * 100) if total_tasks > 0 else 0,
                },
                'category_usage': category_usage,
                'priority_distribution': priority_distribution,
                'context_by_source': context_by_source,
                'productivity_score': self._calculate_productivity_score(user),
            }
            
        except Exception as e:
            logger.error(f"Error analyzing user patterns: {e}")
            return {}

    def _get_default_prioritization(self, task: Task) -> Dict[str, Any]:
        """Get default prioritization when AI is not available"""
        return {
            'success': False,
            'priority_score': 0.5,
            'recommended_priority': task.priority,
            'suggestions': {
                'enhanced_description': task.description,
                'suggestions': {},
                'priority_factors': [],
            },
        }

    def _get_default_categories(self) -> List[str]:
        """Get default category suggestions"""
        return ['Work', 'Personal', 'Health', 'Learning', 'Finance']

    def _get_default_recommendations(self) -> Dict[str, Any]:
        """Get default recommendations when AI is not available"""
        return {
            'recommendations': [],
            'workload_analysis': {
                'current_load': 'medium',
                'suggested_actions': ['Review your task list', 'Set priorities for the day'],
                'time_management_tips': ['Break large tasks into smaller ones', 'Use time blocking'],
            }
        }

    def _calculate_productivity_score(self, user) -> float:
        """Calculate a productivity score for the user"""
        try:
            tasks = Task.objects.filter(user=user)
            if not tasks.exists():
                return 0.0
            
            completed_tasks = tasks.filter(status='completed').count()
            total_tasks = tasks.count()
            completion_rate = completed_tasks / total_tasks
            
            # Factor in overdue tasks
            overdue_tasks = sum(1 for task in tasks if task.is_overdue())
            overdue_penalty = min(overdue_tasks / total_tasks, 0.3)  # Max 30% penalty
            
            # Factor in priority adherence
            high_priority_completed = tasks.filter(
                priority__in=['high', 'urgent'],
                status='completed'
            ).count()
            high_priority_total = tasks.filter(priority__in=['high', 'urgent']).count()
            priority_score = high_priority_completed / high_priority_total if high_priority_total > 0 else 1.0
            
            # Calculate final score
            score = (completion_rate * 0.6 + priority_score * 0.4) * (1 - overdue_penalty)
            return max(0.0, min(1.0, score))
            
        except Exception as e:
            logger.error(f"Error calculating productivity score: {e}")
            return 0.5

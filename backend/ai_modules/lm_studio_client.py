import requests
import json
import logging
from typing import Dict, List, Optional, Any
from django.conf import settings

logger = logging.getLogger(__name__)


class LMStudioClient:
    """
    Client for interacting with LM Studio local LLM server
    """
    
    def __init__(self):
        self.base_url = settings.LM_STUDIO_URL
        self.api_key = settings.LM_STUDIO_API_KEY
        self.session = requests.Session()
        self.session.headers.update({
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {self.api_key}' if self.api_key != 'not-needed-for-local' else ''
        })

    def _make_request(self, endpoint: str, data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Make a request to the LM Studio API"""
        try:
            url = f"{self.base_url}{endpoint}"
            response = self.session.post(url, json=data, timeout=30)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            logger.error(f"LM Studio API request failed: {e}")
            return None
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse LM Studio response: {e}")
            return None

    def analyze_context(self, content: str, source_type: str) -> Optional[Dict[str, Any]]:
        """
        Analyze context content for insights, sentiment, and keywords
        """
        prompt = f"""
        Analyze the following {source_type} content and provide insights:
        
        Content: {content}
        
        Please provide a JSON response with the following structure:
        {{
            "sentiment_score": float,  // -1 to 1, where -1 is negative, 1 is positive
            "urgency_score": float,    // 0 to 1, where 0 is low urgency, 1 is high urgency
            "keywords": ["keyword1", "keyword2", ...],
            "topics": ["topic1", "topic2", ...],
            "insights": {{
                "summary": "Brief summary of the content",
                "action_items": ["action1", "action2", ...],
                "deadlines": ["deadline1", "deadline2", ...],
                "priority_indicators": ["indicator1", "indicator2", ...]
            }}
        }}
        """
        
        data = {
            "model": "local-model",  # LM Studio will use the loaded model
            "messages": [
                {"role": "system", "content": "You are an AI assistant that analyzes text content and provides structured insights."},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.3,
            "max_tokens": 1000
        }
        
        response = self._make_request("/chat/completions", data)
        if response and 'choices' in response:
            try:
                content = response['choices'][0]['message']['content']
                return json.loads(content)
            except (json.JSONDecodeError, KeyError, IndexError) as e:
                logger.error(f"Failed to parse context analysis response: {e}")
                return None
        return None

    def prioritize_task(self, task_data: Dict[str, Any], context_data: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        """
        Prioritize a task based on its details and context
        """
        context_summary = "\n".join([f"{entry['source_type']}: {entry['content'][:200]}..." for entry in context_data])
        
        prompt = f"""
        Analyze the following task and context to determine priority and suggestions:
        
        Task:
        - Title: {task_data.get('title', '')}
        - Description: {task_data.get('description', '')}
        - Category: {task_data.get('category', '')}
        - Current Priority: {task_data.get('priority', 'medium')}
        
        Recent Context:
        {context_summary}
        
        Please provide a JSON response with the following structure:
        {{
            "priority_score": float,  // 0 to 1, where 0 is low priority, 1 is high priority
            "recommended_priority": "low|medium|high|urgent",
            "deadline_suggestion": "YYYY-MM-DD HH:MM:SS or null",
            "estimated_duration": int,  // in minutes
            "enhanced_description": "AI-enhanced task description",
            "suggestions": {{
                "category_suggestion": "suggested_category",
                "tags": ["tag1", "tag2", ...],
                "related_context": ["context1", "context2", ...],
                "urgency_factors": ["factor1", "factor2", ...]
            }}
        }}
        """
        
        data = {
            "model": "local-model",
            "messages": [
                {"role": "system", "content": "You are an AI assistant that helps prioritize tasks based on context and user data."},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.2,
            "max_tokens": 800
        }
        
        response = self._make_request("/chat/completions", data)
        if response and 'choices' in response:
            try:
                content = response['choices'][0]['message']['content']
                return json.loads(content)
            except (json.JSONDecodeError, KeyError, IndexError) as e:
                logger.error(f"Failed to parse task prioritization response: {e}")
                return None
        return None

    def suggest_categories(self, task_title: str, task_description: str) -> Optional[List[str]]:
        """
        Suggest categories for a task based on its content
        """
        prompt = f"""
        Based on the following task, suggest 3-5 relevant categories:
        
        Task Title: {task_title}
        Task Description: {task_description}
        
        Please provide a JSON response with the following structure:
        {{
            "suggested_categories": ["category1", "category2", "category3", "category4", "category5"]
        }}
        """
        
        data = {
            "model": "local-model",
            "messages": [
                {"role": "system", "content": "You are an AI assistant that suggests relevant categories for tasks."},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.3,
            "max_tokens": 200
        }
        
        response = self._make_request("/chat/completions", data)
        if response and 'choices' in response:
            try:
                content = response['choices'][0]['message']['content']
                result = json.loads(content)
                return result.get('suggested_categories', [])
            except (json.JSONDecodeError, KeyError, IndexError) as e:
                logger.error(f"Failed to parse category suggestions response: {e}")
                return None
        return None

    def enhance_task_description(self, title: str, description: str, context_data: List[Dict[str, Any]]) -> Optional[str]:
        """
        Enhance task description with context-aware details
        """
        context_summary = "\n".join([f"{entry['source_type']}: {entry['content'][:100]}..." for entry in context_data])
        
        prompt = f"""
        Enhance the following task description with context-aware details:
        
        Task Title: {title}
        Current Description: {description}
        
        Relevant Context:
        {context_summary}
        
        Please provide an enhanced description that includes:
        - More specific details based on context
        - Actionable steps if applicable
        - Important considerations from the context
        - Any deadlines or time constraints mentioned
        
        Return only the enhanced description text.
        """
        
        data = {
            "model": "local-model",
            "messages": [
                {"role": "system", "content": "You are an AI assistant that enhances task descriptions with context-aware details."},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.4,
            "max_tokens": 500
        }
        
        response = self._make_request("/chat/completions", data)
        if response and 'choices' in response:
            try:
                return response['choices'][0]['message']['content'].strip()
            except (KeyError, IndexError) as e:
                logger.error(f"Failed to parse enhanced description response: {e}")
                return None
        return None

    def get_task_recommendations(self, user_tasks: List[Dict[str, Any]], context_data: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        """
        Get AI-powered task recommendations based on user's task history and context
        """
        tasks_summary = "\n".join([f"- {task['title']} ({task['status']})" for task in user_tasks])
        context_summary = "\n".join([f"{entry['source_type']}: {entry['content'][:100]}..." for entry in context_data])
        
        prompt = f"""
        Based on the user's current tasks and recent context, provide recommendations:
        
        Current Tasks:
        {tasks_summary}
        
        Recent Context:
        {context_summary}
        
        Please provide a JSON response with the following structure:
        {{
            "recommendations": [
                {{
                    "type": "priority_adjustment|new_task|deadline_update|category_change",
                    "task_id": "id or null",
                    "suggestion": "description of the recommendation",
                    "reasoning": "why this recommendation is made",
                    "priority": "low|medium|high"
                }}
            ],
            "workload_analysis": {{
                "current_load": "low|medium|high",
                "suggested_actions": ["action1", "action2", ...],
                "time_management_tips": ["tip1", "tip2", ...]
            }}
        }}
        """
        
        data = {
            "model": "local-model",
            "messages": [
                {"role": "system", "content": "You are an AI assistant that provides task management recommendations."},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.3,
            "max_tokens": 1000
        }
        
        response = self._make_request("/chat/completions", data)
        if response and 'choices' in response:
            try:
                content = response['choices'][0]['message']['content']
                return json.loads(content)
            except (json.JSONDecodeError, KeyError, IndexError) as e:
                logger.error(f"Failed to parse task recommendations response: {e}")
                return None
        return None

    def is_available(self) -> bool:
        """Check if LM Studio is available"""
        try:
            response = self.session.get(f"{self.base_url}/models", timeout=5)
            return response.status_code == 200
        except:
            return False






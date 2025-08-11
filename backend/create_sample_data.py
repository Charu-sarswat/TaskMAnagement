#!/usr/bin/env python
"""
Script to create sample data for Smart Todo application
Run with: python create_sample_data.py
"""

import os
import sys
import django
from datetime import datetime, timedelta
from django.utils import timezone

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from apps.users.models import User
from apps.categories.models import Category
from apps.tasks.models import Task
from apps.context.models import ContextEntry


def create_sample_data():
    print("Creating sample data for Smart Todo application...")
    
    # Create sample categories
    categories = [
        {'name': 'Work', 'color': '#3B82F6'},
        {'name': 'Personal', 'color': '#10B981'},
        {'name': 'Health', 'color': '#EF4444'},
        {'name': 'Learning', 'color': '#8B5CF6'},
        {'name': 'Finance', 'color': '#F59E0B'},
    ]
    
    created_categories = []
    for cat_data in categories:
        category, created = Category.objects.get_or_create(
            name=cat_data['name'],
            defaults={'color': cat_data['color']}
        )
        created_categories.append(category)
        if created:
            print(f"✅ Created category: {category.name}")
    
    # Create sample user if not exists
    user, created = User.objects.get_or_create(
        username='demo_user',
        defaults={
            'email': 'demo@example.com',
            'first_name': 'Demo',
            'last_name': 'User',
            'is_active': True
        }
    )
    if created:
        user.set_password('demo123')
        user.save()
        print(f"✅ Created user: {user.username}")
    else:
        print(f"✅ Using existing user: {user.username}")
    
    # Create sample tasks
    tasks_data = [
        {
            'title': 'Complete Smart Todo Backend',
            'description': 'Finish the Django REST API development with AI integration',
            'category': 'Work',
            'priority': 'high',
            'status': 'in_progress',
            'deadline': timezone.now() + timedelta(days=3)
        },
        {
            'title': 'Learn React Hooks',
            'description': 'Study React hooks for frontend development',
            'category': 'Learning',
            'priority': 'medium',
            'status': 'pending',
            'deadline': timezone.now() + timedelta(days=7)
        },
        {
            'title': 'Gym Workout',
            'description': 'Complete strength training routine',
            'category': 'Health',
            'priority': 'medium',
            'status': 'pending',
            'deadline': timezone.now() + timedelta(days=1)
        },
        {
            'title': 'Pay Electricity Bill',
            'description': 'Pay monthly electricity bill online',
            'category': 'Finance',
            'priority': 'high',
            'status': 'pending',
            'deadline': timezone.now() + timedelta(days=2)
        },
        {
            'title': 'Call Mom',
            'description': 'Weekly call to check on family',
            'category': 'Personal',
            'priority': 'low',
            'status': 'completed',
            'deadline': timezone.now() - timedelta(days=1)
        }
    ]
    
    for task_data in tasks_data:
        category = Category.objects.get(name=task_data['category'])
        task, created = Task.objects.get_or_create(
            title=task_data['title'],
            user=user,
            defaults={
                'description': task_data['description'],
                'category': category,
                'priority': task_data['priority'],
                'status': task_data['status'],
                'deadline': task_data['deadline'],
                'estimated_duration': 60
            }
        )
        if created:
            print(f"✅ Created task: {task.title}")
    
    # Create sample context entries
    context_data = [
        {
            'content': 'Important meeting tomorrow at 10 AM with the development team',
            'source_type': 'notes'
        },
        {
            'content': 'Received email about project deadline extension',
            'source_type': 'email'
        },
        {
            'content': 'WhatsApp message from boss: "Great work on the API!"',
            'source_type': 'whatsapp'
        },
        {
            'content': 'Calendar reminder: Team standup at 9 AM',
            'source_type': 'calendar'
        },
        {
            'content': 'Need to buy groceries: milk, bread, eggs',
            'source_type': 'notes'
        }
    ]
    
    for context_data_item in context_data:
        context_entry, created = ContextEntry.objects.get_or_create(
            content=context_data_item['content'],
            user=user,
            defaults={
                'source_type': context_data_item['source_type']
            }
        )
        if created:
            print(f"✅ Created context entry: {context_entry.get_content_preview(50)}")
    
    print("\n🎉 Sample data creation completed!")
    print(f"📊 Created {len(created_categories)} categories")
    print(f"👤 User: {user.username}")
    print(f"📋 Tasks: {Task.objects.filter(user=user).count()}")
    print(f"📝 Context entries: {ContextEntry.objects.filter(user=user).count()}")
    
    print("\n🔗 Test your API endpoints:")
    print(f"   Admin: http://127.0.0.1:8000/admin/")
    print(f"   Tasks: http://127.0.0.1:8000/api/v1/tasks/")
    print(f"   Context: http://127.0.0.1:8000/api/v1/context/")
    print(f"   Categories: http://127.0.0.1:8000/api/v1/categories/")


if __name__ == '__main__':
    create_sample_data()






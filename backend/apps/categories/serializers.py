from rest_framework import serializers
from .models import Category


class CategorySerializer(serializers.ModelSerializer):
    """Serializer for Category model"""
    color_class = serializers.SerializerMethodField()
    task_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Category
        fields = [
            'id', 'name', 'color', 'color_class', 'usage_frequency', 
            'task_count', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'usage_frequency', 'created_at', 'updated_at']
    
    def get_color_class(self, obj):
        return obj.get_color_class()
    
    def get_task_count(self, obj):
        return obj.tasks.count()


class CategoryCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating new categories"""
    
    class Meta:
        model = Category
        fields = ['name', 'color']
    
    def validate_name(self, value):
        """Check that the category name is unique"""
        if Category.objects.filter(name__iexact=value).exists():
            raise serializers.ValidationError("A category with this name already exists.")
        return value
    
    def validate_color(self, value):
        """Validate hex color format"""
        if not value.startswith('#') or len(value) != 7:
            raise serializers.ValidationError("Color must be a valid hex color (e.g., #3B82F6)")
        return value


class CategoryUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating categories"""
    
    class Meta:
        model = Category
        fields = ['name', 'color']
    
    def validate_name(self, value):
        """Check that the category name is unique (excluding current instance)"""
        instance = self.instance
        if Category.objects.filter(name__iexact=value).exclude(id=instance.id).exists():
            raise serializers.ValidationError("A category with this name already exists.")
        return value
    
    def validate_color(self, value):
        """Validate hex color format"""
        if not value.startswith('#') or len(value) != 7:
            raise serializers.ValidationError("Color must be a valid hex color (e.g., #3B82F6)")
        return value


class CategoryUsageSerializer(serializers.ModelSerializer):
    """Serializer for category usage statistics"""
    task_count = serializers.SerializerMethodField()
    completion_rate = serializers.SerializerMethodField()
    
    class Meta:
        model = Category
        fields = ['id', 'name', 'color', 'usage_frequency', 'task_count', 'completion_rate']
    
    def get_task_count(self, obj):
        return obj.tasks.count()
    
    def get_completion_rate(self, obj):
        tasks = obj.tasks.all()
        if not tasks:
            return 0.0
        completed_tasks = tasks.filter(status='completed').count()
        return (completed_tasks / tasks.count()) * 100






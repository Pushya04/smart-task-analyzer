from rest_framework import serializers
from .models import Task


class TaskSerializer(serializers.ModelSerializer):
    """
    Serializer for Task model with validation.
    """
    class Meta:
        model = Task
        fields = ['id', 'title', 'due_date', 'estimated_hours', 'importance', 'dependencies', 'created_at']
        read_only_fields = ['id', 'created_at']
    
    def validate_importance(self, value):
        """Validate importance is between 1-10"""
        if value < 1 or value > 10:
            raise serializers.ValidationError("Importance must be between 1 and 10")
        return value
    
    def validate_estimated_hours(self, value):
        """Validate estimated hours is positive"""
        if value <= 0:
            raise serializers.ValidationError("Estimated hours must be greater than 0")
        return value


class TaskAnalysisSerializer(serializers.Serializer):
    """
    Serializer for task analysis input (without saving to database).
    """
    title = serializers.CharField(max_length=255)
    due_date = serializers.DateField()
    estimated_hours = serializers.FloatField()
    importance = serializers.IntegerField(min_value=1, max_value=10)
    dependencies = serializers.ListField(
        child=serializers.IntegerField(),
        default=list,
        required=False
    )
    
    def validate_estimated_hours(self, value):
        """Validate estimated hours is positive"""
        if value <= 0:
            raise serializers.ValidationError("Estimated hours must be greater than 0")
        return value


class TaskWithScoreSerializer(serializers.Serializer):
    """
    Serializer for tasks with calculated priority scores.
    """
    title = serializers.CharField()
    due_date = serializers.DateField()
    estimated_hours = serializers.FloatField()
    importance = serializers.IntegerField()
    dependencies = serializers.ListField(child=serializers.IntegerField())
    priority_score = serializers.FloatField()
    score_breakdown = serializers.DictField()

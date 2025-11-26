from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator


class Task(models.Model):
    """
    Task model representing a single task with priority scoring capabilities.
    Supports both anonymous (demo) and authenticated users.
    """
    # Core task fields
    title = models.CharField(max_length=255)
    due_date = models.DateField()
    estimated_hours = models.FloatField()
    importance = models.IntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(10)],
        help_text="Importance rating from 1-10"
    )
    dependencies = models.JSONField(
        default=list,
        blank=True,
        help_text="List of task IDs this task depends on"
    )
    
    # User and permission fields (null=True for demo mode)
    user = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        related_name='tasks',
        null=True,
        blank=True,
        help_text="Owner of the task. Null for demo/anonymous tasks"
    )
    
    # Status and ordering
    status = models.CharField(
        max_length=20,
        choices=[
            ('todo', 'To Do'),
            ('in_progress', 'In Progress'),
            ('done', 'Done')
        ],
        default='todo'
    )
    order = models.IntegerField(
        default=0,
        help_text="Custom ordering for drag-and-drop"
    )
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['order', '-created_at']
        indexes = [
            models.Index(fields=['user', 'status']),
            models.Index(fields=['due_date']),
        ]
    
    def __str__(self):
        return self.title
    
    @property
    def is_demo(self):
        """Check if this is a demo task (no user)"""
        return self.user is None


class UserProfile(models.Model):
    """
    Extended user profile for additional settings and preferences.
    """
    user = models.OneToOneField(
        User, 
        on_delete=models.CASCADE, 
        related_name='profile'
    )
    avatar = models.ImageField(
        upload_to='avatars/', 
        null=True, 
        blank=True
    )
    bio = models.TextField(
        max_length=500, 
        blank=True
    )
    timezone = models.CharField(
        max_length=50, 
        default='UTC'
    )
    notification_settings = models.JSONField(
        default=dict,
        blank=True,
        help_text="User notification preferences"
    )
    theme_preference = models.CharField(
        max_length=10,
        choices=[
            ('light', 'Light'),
            ('dark', 'Dark'),
            ('auto', 'Auto')
        ],
        default='dark'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.user.username}'s profile"


class TaskTemplate(models.Model):
    """
    Reusable task templates for quick task creation.
    """
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    estimated_hours = models.FloatField()
    importance = models.IntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(10)]
    )
    user = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        related_name='templates'
    )
    is_public = models.BooleanField(
        default=False,
        help_text="Allow other users to see this template"
    )
    category = models.CharField(
        max_length=100,
        blank=True,
        help_text="Template category (e.g., work, personal, study)"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'is_public']),
        ]
    
    def __str__(self):
        return self.name


class RecurrencePattern(models.Model):
    """
    Defines recurrence pattern for recurring tasks.
    """
    FREQUENCY_CHOICES = [
        ('daily', 'Daily'),
        ('weekly', 'Weekly'),
        ('monthly', 'Monthly'),
        ('yearly', 'Yearly'),
    ]
    
    frequency = models.CharField(
        max_length=20,
        choices=FREQUENCY_CHOICES
    )
    interval = models.IntegerField(
        default=1,
        validators=[MinValueValidator(1)],
        help_text="Repeat every X days/weeks/months/years"
    )
    end_date = models.DateField(
        null=True,
        blank=True,
        help_text="When to stop recurring"
    )
    end_count = models.IntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1)],
        help_text="Number of occurrences before stopping"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.get_frequency_display()} - every {self.interval}"

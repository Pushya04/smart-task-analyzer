from django.urls import path
from . import views

urlpatterns = [
    # Task analysis and suggestions (original)
    path('tasks/analyze/', views.analyze_tasks, name='analyze-tasks'),
    path('tasks/suggest/', views.suggest_tasks, name='suggest-tasks'),
    
    # Authentication endpoints
    path('auth/register/', views.register_user, name='register'),
    path('auth/login/', views.login_user, name='login'),
    path('auth/logout/', views.logout_user, name='logout'),
    path('auth/me/', views.get_current_user, name='current-user'),
    
    # Task CRUD endpoints
    path('tasks/my/', views.user_tasks, name='user-tasks'),
    path('tasks/<int:task_id>/', views.task_detail, name='task-detail'),
    path('tasks/<int:task_id>/delete/', views.delete_task, name='delete-task'),
    path('tasks/<int:task_id>/status/', views.update_task_status, name='update-task-status'),
    path('tasks/reorder/', views.reorder_tasks, name='reorder-tasks'),
    
    # Health check
    path('health/', views.health_check, name='health-check'),
]

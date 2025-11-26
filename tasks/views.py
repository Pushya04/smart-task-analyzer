"""
API Views for Smart Task Analyzer
"""

from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from rest_framework.authtoken.models import Token
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from .serializers import TaskAnalysisSerializer, TaskWithScoreSerializer
from .priority_algorithm import PriorityCalculator
from .models import Task, UserProfile
from datetime import date


@api_view(['POST'])
def analyze_tasks(request):
    """
    Analyze and score a list of tasks.
    
    POST /api/tasks/analyze/
    
    Request body:
    {
        "tasks": [
            {
                "title": "Fix login bug",
                "due_date": "2025-11-30",
                "estimated_hours": 3,
                "importance": 8,
                "dependencies": []
            },
            ...
        ],
        "weights": {  // Optional custom weights
            "urgency": 0.35,
            "importance": 0.30,
            "effort": 0.15,
            "dependencies": 0.20
        }
    }
    
    Response:
    {
        "tasks": [
            {
                ...task data...,
                "priority_score": 8.5,
                "score_breakdown": {...}
            },
            ...
        ],
        "errors": []
    }
    """
    # Validate request data
    tasks_data = request.data.get('tasks', [])
    custom_weights = request.data.get('weights', None)
    
    if not tasks_data:
        return Response(
            {'error': 'No tasks provided'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Validate each task
    serializer = TaskAnalysisSerializer(data=tasks_data, many=True)
    if not serializer.is_valid():
        return Response(
            {'error': 'Invalid task data', 'details': serializer.errors},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Calculate priorities
    try:
        calculator = PriorityCalculator(weights=custom_weights)
        scored_tasks, errors = calculator.analyze_tasks(serializer.validated_data)
        
        # Serialize response
        response_serializer = TaskWithScoreSerializer(scored_tasks, many=True)
        
        return Response({
            'tasks': response_serializer.data,
            'errors': errors,
            'total_tasks': len(scored_tasks),
            'weights_used': calculator.weights
        })
        
    except Exception as e:
        return Response(
            {'error': f'Error analyzing tasks: {str(e)}'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['POST'])
def suggest_tasks(request):
    """
    Suggest top 3 tasks to work on today with explanations.
    
    POST /api/tasks/suggest/
    
    Request body: Same as analyze_tasks
    
    Response:
    {
        "suggestions": [
            {
                "rank": 1,
                "task": {...task with score...},
                "recommendation": "Why you should work on this",
                "next_action": "Specific next step"
            },
            ...
        ]
    }
    """
    # Validate request data
    tasks_data = request.data.get('tasks', [])
    custom_weights = request.data.get('weights', None)
    
    if not tasks_data:
        return Response(
            {'error': 'No tasks provided'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Validate each task
    serializer = TaskAnalysisSerializer(data=tasks_data, many=True)
    if not serializer.is_valid():
        return Response(
            {'error': 'Invalid task data', 'details': serializer.errors},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Calculate priorities
    try:
        calculator = PriorityCalculator(weights=custom_weights)
        scored_tasks, errors = calculator.analyze_tasks(serializer.validated_data)
        
        # Get top 3 tasks
        top_tasks = scored_tasks[:3]
        
        # Generate recommendations
        suggestions = []
        for rank, task in enumerate(top_tasks, 1):
            suggestion = generate_recommendation(task, rank, errors)
            suggestions.append(suggestion)
        
        return Response({
            'suggestions': suggestions,
            'total_analyzed': len(scored_tasks),
            'errors': errors
        })
        
    except Exception as e:
        return Response(
            {'error': f'Error generating suggestions: {str(e)}'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


def generate_recommendation(task: dict, rank: int, errors: list) -> dict:
    """
    Generate a detailed recommendation for a task.
    """
    breakdown = task['score_breakdown']
    
    # Analyze why this task is high priority
    reasons = []
    
    # Check urgency
    urgency_info = breakdown['urgency']
    if urgency_info['score'] >= 8:
        reasons.append(urgency_info['explanation'])
    
    # Check importance
    importance_info = breakdown['importance']
    if importance_info['score'] >= 7:
        reasons.append(importance_info['explanation'])
    
    # Check effort
    effort_info = breakdown['effort']
    if effort_info['score'] >= 8:
        reasons.append(f"Quick win - {effort_info['explanation']}")
    
    # Check dependencies
    dep_info = breakdown['dependencies']
    if dep_info['score'] >= 7:
        reasons.append(dep_info['explanation'])
    
    # Generate recommendation text
    if rank == 1:
        recommendation = f"🎯 TOP PRIORITY: {'. '.join(reasons)}"
        next_action = f"Start working on '{task['title']}' immediately!"
    elif rank == 2:
        recommendation = f"⭐ HIGH PRIORITY: {'. '.join(reasons)}"
        next_action = f"Schedule '{task['title']}' after completing your top task."
    else:
        recommendation = f"✓ RECOMMENDED: {'. '.join(reasons)}"
        next_action = f"Plan '{task['title']}' for later today or tomorrow."
    
    return {
        'rank': rank,
        'task': TaskWithScoreSerializer(task).data,
        'recommendation': recommendation,
        'next_action': next_action,
        'key_factors': {
            'urgency': urgency_info['explanation'],
            'importance': importance_info['explanation'],
            'effort': effort_info['explanation'],
            'dependencies': dep_info['explanation']
        }
    }


# ========== AUTHENTICATION ENDPOINTS ==========

@api_view(['POST'])
@permission_classes([AllowAny])
def register_user(request):
    """
    Register a new user.
    
    POST /api/auth/register/
    
    Request:
    {
        "username": "johndoe",
        "password": "securepass123",
        "email": "john@example.com"  // Optional
    }
    
    Response:
    {
        "user": {"id": 1, "username": "johndoe", "email": "john@example.com"},
        "token": "abc123...",
        "message": "Registration successful"
    }
    """
    username = request.data.get('username')
    password = request.data.get('password')
    email = request.data.get('email', '')
    
    # Validation
    if not username or not password:
        return Response(
            {'error': 'Username and password are required'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    if len(password) < 6:
        return Response(
            {'error': 'Password must be at least 6 characters'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    if User.objects.filter(username=username).exists():
        return Response(
            {'error': 'Username already exists'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    try:
        # Create user
        user = User.objects.create_user(
            username=username,
            password=password,
            email=email
        )
        
        # Create user profile
        UserProfile.objects.create(user=user)
        
        # Generate auth token
        token, _ = Token.objects.get_or_create(user=user)
        
        return Response({
            'user': {
                'id': user.id,
                'username': user.username,
                'email': user.email
            },
            'token': token.key,
            'message': 'Registration successful'
        }, status=status.HTTP_201_CREATED)
        
    except Exception as e:
        return Response(
            {'error': f'Error creating user: {str(e)}'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['POST'])
@permission_classes([AllowAny])
def login_user(request):
    """
    Login existing user.
    
    POST /api/auth/login/
    
    Request:
    {
        "username": "johndoe",
        "password": "securepass123"
    }
    
    Response:
    {
        "user": {"id": 1, "username": "johndoe", "email": "john@example.com"},
        "token": "abc123...",
        "message": "Login successful"
    }
    """
    username = request.data.get('username')
    password = request.data.get('password')
    
    if not username or not password:
        return Response(
            {'error': 'Username and password are required'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Authenticate
    user = authenticate(username=username, password=password)
    
    if user is not None:
        # Login the user
        login(request, user)
        
        # Get or create token
        token, _ = Token.objects.get_or_create(user=user)
        
        return Response({
            'user': {
                'id': user.id,
                'username': user.username,
                'email': user.email
            },
            'token': token.key,
            'message': 'Login successful'
        })
    else:
        return Response(
            {'error': 'Invalid credentials'},
            status=status.HTTP_401_UNAUTHORIZED
        )


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def logout_user(request):
    """
    Logout current user.
    
    POST /api/auth/logout/
    Headers: Authorization: Token abc123...
    
    Response:
    {
        "message": "Logout successful"
    }
    """
    try:
        # Delete the user's token
        request.user.auth_token.delete()
        logout(request)
        
        return Response({
            'message': 'Logout successful'
        })
    except Exception as e:
        return Response(
            {'error': f'Error during logout: {str(e)}'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_current_user(request):
    """
    Get current authenticated user info.
    
    GET /api/auth/me/
    Headers: Authorization: Token abc123...
    
    Response:
    {
        "user": {
            "id": 1,
            "username": "johndoe",
            "email": "john@example.com",
            "profile": {
                "theme_preference": "dark",
                "timezone": "UTC"
            }
        }
    }
    """
    user = request.user
    profile = user.profile if hasattr(user, 'profile') else None
    
    return Response({
        'user': {
            'id': user.id,
            'username': user.username,
            'email': user.email,
            'profile': {
                'theme_preference': profile.theme_preference if profile else 'dark',
                'timezone': profile.timezone if profile else 'UTC'
            } if profile else None
        }
    })


# ========== CRUD ENDPOINTS ==========

@api_view(['GET', 'PUT', 'PATCH'])
@permission_classes([IsAuthenticated])
def task_detail(request, task_id):
    """
    Get, update, or partially update a task.
    
    GET /api/tasks/<id>/
    PUT /api/tasks/<id>/     - Full update
    PATCH /api/tasks/<id>/   - Partial update
    """
    try:
        task = Task.objects.get(id=task_id, user=request.user)
    except Task.DoesNotExist:
        return Response(
            {'error': 'Task not found'},
            status=status.HTTP_404_NOT_FOUND
        )
    
    if request.method == 'GET':
        # Return task details
        from .serializers import TaskSerializer
        serializer = TaskSerializer(task)
        return Response(serializer.data)
    
    elif request.method in ['PUT', 'PATCH']:
        # Update task
        from .serializers import TaskSerializer
        partial = request.method == 'PATCH'
        serializer = TaskSerializer(task, data=request.data, partial=partial)
        
        if serializer.is_valid():
            serializer.save()
            return Response({
                'message': 'Task updated successfully',
                'task': serializer.data
            })
        return Response(
            {'error': 'Invalid data', 'details': serializer.errors},
            status=status.HTTP_400_BAD_REQUEST
        )


@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def delete_task(request, task_id):
    """
    Delete a task.
    
    DELETE /api/tasks/<id>/delete/
    """
    try:
        task = Task.objects.get(id=task_id, user=request.user)
        task_title = task.title
        task.delete()
        
        return Response({
            'message': f'Task "{task_title}" deleted successfully'
        }, status=status.HTTP_200_OK)
        
    except Task.DoesNotExist:
        return Response(
            {'error': 'Task not found'},
            status=status.HTTP_404_NOT_FOUND
        )


@api_view(['PATCH'])
@permission_classes([IsAuthenticated])
def update_task_status(request, task_id):
    """
    Update task status.
    
    PATCH /api/tasks/<id>/status/
    
    Request:
    {
        "status": "in_progress"  // todo, in_progress, or done
    }
    """
    try:
        task = Task.objects.get(id=task_id, user=request.user)
    except Task.DoesNotExist:
        return Response(
            {'error': 'Task not found'},
            status=status.HTTP_404_NOT_FOUND
        )
    
    new_status = request.data.get('status')
    
    if new_status not in ['todo', 'in_progress', 'done']:
        return Response(
            {'error': 'Invalid status. Must be: todo, in_progress, or done'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    task.status = new_status
    task.save()
    
    return Response({
        'message': 'Status updated successfully',
        'task': {
            'id': task.id,
            'title': task.title,
            'status': task.status
        }
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def user_tasks(request):
    """
    Get all tasks for the current user.
    
    GET /api/tasks/my/
    
    Query params:
    - status: Filter by status (todo, in_progress, done)
    - ordering: Order by field (e.g., -created_at, due_date)
    """
    tasks = Task.objects.filter(user=request.user)
    
    # Filter by status if provided
    status_filter = request.GET.get('status')
    if status_filter:
        tasks = tasks.filter(status=status_filter)
    
    # Order if specified
    ordering = request.GET.get('ordering', '-created_at')
    tasks = tasks.order_by(ordering)
    
    from .serializers import TaskSerializer
    serializer = TaskSerializer(tasks, many=True)
    
    return Response({
        'tasks': serializer.data,
        'count': tasks.count()
    })


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def reorder_tasks(request):
    """
    Reorder tasks based on a list of IDs.
    
    POST /api/tasks/reorder/
    
    Request:
    {
        "task_ids": [3, 1, 2]  // List of IDs in new order
    }
    """
    task_ids = request.data.get('task_ids', [])
    
    if not task_ids:
        return Response(
            {'error': 'No task IDs provided'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    try:
        # Verify all tasks belong to user
        user_tasks = Task.objects.filter(user=request.user, id__in=task_ids)
        if user_tasks.count() != len(task_ids):
            return Response(
                {'error': 'One or more tasks not found or do not belong to you'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Update order
        # We iterate through the input list to assign the new order
        for index, task_id in enumerate(task_ids):
            Task.objects.filter(id=task_id).update(order=index)
            
        return Response({'message': 'Tasks reordered successfully'})
        
    except Exception as e:
        return Response(
            {'error': f'Error reordering tasks: {str(e)}'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET'])
def health_check(request):
    """Simple health check endpoint"""
    return Response({
        'status': 'healthy',
        'service': 'Smart Task Analyzer API',
        'version': '2.0.0',
        'features': {
            'authentication': True,
            'crud_operations': True,
            'demo_mode': True,
            'drag_and_drop': True
        }
    })

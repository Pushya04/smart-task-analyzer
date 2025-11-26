"""
Priority Algorithm for Smart Task Analyzer

Design Decisions:
1. Multi-factor scoring with configurable weights
2. Urgency: Exponential curve for approaching deadlines
3. Importance: Linear scaling from user input
4. Effort: Inverse relationship (quick wins get bonus)
5. Dependencies: Tasks blocking others get priority boost
6. Edge case handling: Past due tasks, circular dependencies, invalid data
"""

from datetime import datetime, date
from typing import List, Dict, Any, Tuple


class PriorityCalculator:
    """
    Calculates task priority scores based on multiple weighted factors.
    """
    
    # Default weights for different factors (configurable)
    DEFAULT_WEIGHTS = {
        'urgency': 0.35,      # How soon it's due
        'importance': 0.30,    # User-provided importance
        'effort': 0.15,        # Quick wins bonus
        'dependencies': 0.20,  # Blocks other tasks
    }
    
    def __init__(self, weights: Dict[str, float] = None):
        """
        Initialize calculator with optional custom weights.
        
        Args:
            weights: Dictionary of weight factors (must sum to 1.0)
        """
        self.weights = weights or self.DEFAULT_WEIGHTS
        
        # Validate weights sum to 1.0
        total = sum(self.weights.values())
        if abs(total - 1.0) > 0.01:
            raise ValueError(f"Weights must sum to 1.0, got {total}")
    
    def calculate_urgency_score(self, due_date: date, current_date: date = None) -> Tuple[float, str]:
        """
        Calculate urgency score based on due date.
        
        Uses exponential curve:
        - Past due: Maximum urgency (10.0)
        - Due today: Very high urgency (9.0)
        - Due in 1-3 days: High urgency (7-8)
        - Due in 4-7 days: Medium urgency (5-7)
        - Due in 8+ days: Lower urgency (declining)
        
        Returns:
            Tuple of (score, explanation)
        """
        if current_date is None:
            current_date = date.today()
        
        days_until_due = (due_date - current_date).days
        
        if days_until_due < 0:
            # Past due - maximum urgency with penalty days
            score = min(10.0, 10.0 + abs(days_until_due) * 0.1)
            return (score, f"OVERDUE by {abs(days_until_due)} days!")
        elif days_until_due == 0:
            return (9.0, "Due TODAY!")
        elif days_until_due <= 3:
            score = 8.0 - (days_until_due - 1) * 0.3
            return (score, f"Due in {days_until_due} days (urgent)")
        elif days_until_due <= 7:
            score = 7.0 - (days_until_due - 3) * 0.5
            return (score, f"Due in {days_until_due} days")
        elif days_until_due <= 14:
            score = 5.0 - (days_until_due - 7) * 0.3
            return (score, f"Due in {days_until_due} days")
        else:
            score = max(1.0, 3.0 - (days_until_due - 14) * 0.1)
            return (score, f"Due in {days_until_due} days (future)")
    
    def calculate_importance_score(self, importance: int) -> Tuple[float, str]:
        """
        Calculate importance score (linear scale from user input).
        
        Args:
            importance: User-provided importance (1-10)
        
        Returns:
            Tuple of (score, explanation)
        """
        if not 1 <= importance <= 10:
            raise ValueError(f"Importance must be 1-10, got {importance}")
        
        level = "critical" if importance >= 8 else "high" if importance >= 6 else "medium" if importance >= 4 else "low"
        return (float(importance), f"Importance: {importance}/10 ({level})")
    
    def calculate_effort_score(self, estimated_hours: float) -> Tuple[float, str]:
        """
        Calculate effort score (inverse - quick wins get higher scores).
        
        Uses curve that rewards quick tasks but doesn't penalize long ones too much:
        - < 1 hour: 10.0 (quick win)
        - 1-2 hours: 8.5-9.5
        - 2-4 hours: 7.0-8.5
        - 4-8 hours: 5.0-7.0
        - 8+ hours: 3.0-5.0
        
        Returns:
            Tuple of (score, explanation)
        """
        if estimated_hours <= 0:
            raise ValueError(f"Estimated hours must be positive, got {estimated_hours}")
        
        if estimated_hours <= 1:
            score = 10.0
            category = "Quick win"
        elif estimated_hours <= 2:
            score = 9.5 - (estimated_hours - 1) * 1.0
            category = "Short task"
        elif estimated_hours <= 4:
            score = 8.5 - (estimated_hours - 2) * 0.75
            category = "Medium task"
        elif estimated_hours <= 8:
            score = 7.0 - (estimated_hours - 4) * 0.5
            category = "Long task"
        else:
            score = max(3.0, 5.0 - (estimated_hours - 8) * 0.2)
            category = "Very long task"
        
        return (score, f"{category} ({estimated_hours}h)")
    
    def calculate_dependency_score(
        self, 
        task_dependencies: List[int], 
        all_tasks: List[Dict[str, Any]],
        task_index: int
    ) -> Tuple[float, str]:
        """
        Calculate dependency score based on how many tasks depend on this one.
        
        Also detects circular dependencies.
        
        Returns:
            Tuple of (score, explanation)
        """
        # Count how many other tasks depend on this one
        blocked_tasks = 0
        for i, other_task in enumerate(all_tasks):
            if i != task_index and task_index in other_task.get('dependencies', []):
                blocked_tasks += 1
        
        # Score increases with number of blocked tasks
        if blocked_tasks == 0:
            score = 3.0
            explanation = "No tasks blocked"
        elif blocked_tasks == 1:
            score = 6.0
            explanation = "Blocks 1 task"
        elif blocked_tasks == 2:
            score = 8.0
            explanation = "Blocks 2 tasks"
        else:
            score = 10.0
            explanation = f"Blocks {blocked_tasks} tasks (critical path!)"
        
        return (score, explanation)
    
    def detect_circular_dependencies(self, tasks: List[Dict[str, Any]]) -> List[str]:
        """
        Detect circular dependencies in task list.
        
        Returns:
            List of error messages for circular dependencies found
        """
        errors = []
        n = len(tasks)
        
        for i in range(n):
            # Check if task depends on itself
            if i in tasks[i].get('dependencies', []):
                errors.append(f"Task {i} '{tasks[i].get('title', 'Unknown')}' depends on itself")
            
            # Check for simple cycles (A -> B -> A)
            for dep_idx in tasks[i].get('dependencies', []):
                if dep_idx >= 0 and dep_idx < n:
                    if i in tasks[dep_idx].get('dependencies', []):
                        errors.append(
                            f"Circular dependency: Task {i} '{tasks[i].get('title', 'Unknown')}' "
                            f"and Task {dep_idx} '{tasks[dep_idx].get('title', 'Unknown')}' "
                            f"depend on each other"
                        )
        
        return errors
    
    def calculate_priority(
        self, 
        task: Dict[str, Any], 
        all_tasks: List[Dict[str, Any]] = None,
        task_index: int = 0,
        current_date: date = None
    ) -> Dict[str, Any]:
        """
        Calculate overall priority score for a task.
        
        Args:
            task: Task dictionary with required fields
            all_tasks: List of all tasks (for dependency analysis)
            task_index: Index of current task in all_tasks
            current_date: Current date (defaults to today)
        
        Returns:
            Dictionary with priority_score and score_breakdown
        """
        all_tasks = all_tasks or [task]
        
        # Convert string dates to date objects if needed
        due_date = task['due_date']
        if isinstance(due_date, str):
            due_date = datetime.strptime(due_date, '%Y-%m-%d').date()
        
        # Calculate individual scores
        urgency_score, urgency_exp = self.calculate_urgency_score(due_date, current_date)
        importance_score, importance_exp = self.calculate_importance_score(task['importance'])
        effort_score, effort_exp = self.calculate_effort_score(task['estimated_hours'])
        dependency_score, dependency_exp = self.calculate_dependency_score(
            task.get('dependencies', []), 
            all_tasks, 
            task_index
        )
        
        # Calculate weighted total
        priority_score = (
            urgency_score * self.weights['urgency'] +
            importance_score * self.weights['importance'] +
            effort_score * self.weights['effort'] +
            dependency_score * self.weights['dependencies']
        )
        
        return {
            'priority_score': round(priority_score, 2),
            'score_breakdown': {
                'urgency': {
                    'score': round(urgency_score, 2),
                    'weight': self.weights['urgency'],
                    'contribution': round(urgency_score * self.weights['urgency'], 2),
                    'explanation': urgency_exp
                },
                'importance': {
                    'score': round(importance_score, 2),
                    'weight': self.weights['importance'],
                    'contribution': round(importance_score * self.weights['importance'], 2),
                    'explanation': importance_exp
                },
                'effort': {
                    'score': round(effort_score, 2),
                    'weight': self.weights['effort'],
                    'contribution': round(effort_score * self.weights['effort'], 2),
                    'explanation': effort_exp
                },
                'dependencies': {
                    'score': round(dependency_score, 2),
                    'weight': self.weights['dependencies'],
                    'contribution': round(dependency_score * self.weights['dependencies'], 2),
                    'explanation': dependency_exp
                }
            }
        }
    
    def analyze_tasks(self, tasks: List[Dict[str, Any]]) -> Tuple[List[Dict[str, Any]], List[str]]:
        """
        Analyze and score a list of tasks.
        
        Returns:
            Tuple of (scored_tasks, errors)
        """
        errors = []
        scored_tasks = []
        
        # Check for circular dependencies
        circular_errors = self.detect_circular_dependencies(tasks)
        errors.extend(circular_errors)
        
        # Score each task
        for i, task in enumerate(tasks):
            try:
                # Validate required fields
                required_fields = ['title', 'due_date', 'estimated_hours', 'importance']
                missing_fields = [f for f in required_fields if f not in task or task[f] is None]
                
                if missing_fields:
                    errors.append(f"Task '{task.get('title', 'Unknown')}' missing fields: {missing_fields}")
                    continue
                
                # Calculate priority
                priority_data = self.calculate_priority(task, tasks, i)
                
                scored_task = {
                    **task,
                    **priority_data
                }
                scored_tasks.append(scored_task)
                
            except Exception as e:
                errors.append(f"Error processing task '{task.get('title', 'Unknown')}': {str(e)}")
        
        # Sort by priority score (highest first)
        scored_tasks.sort(key=lambda x: x['priority_score'], reverse=True)
        
        return scored_tasks, errors

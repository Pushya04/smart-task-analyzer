"""
Unit Tests for Smart Task Analyzer - Priority Algorithm

Tests cover:
1. Urgency scoring (past-due tasks)
2. Circular dependency detection
3. Quick win bonuses (effort scoring)
4. Importance validation
5. Overall priority calculation
6. Edge case handling
"""

from django.test import TestCase
from .priority_algorithm import PriorityCalculator
from datetime import date, timedelta


class PriorityAlgorithmTests(TestCase):
    """
    Comprehensive test suite for the priority algorithm.
    """
    
    def setUp(self):
        """Set up test fixtures"""
        self.calculator = PriorityCalculator()
        self.today = date.today()
    
    # ========================================
    # REQUIRED TESTS (Assignment Requirement)
    # ========================================
    
    def test_past_due_task_gets_highest_urgency(self):
        """
        TEST 1 (REQUIRED): Past-due tasks receive maximum urgency score
        
        Verifies that overdue tasks are properly penalized and prioritized.
        """
        past_date = self.today - timedelta(days=5)
        
        score, explanation = self.calculator.calculate_urgency_score(
            past_date, 
            self.today
        )
        
        # Past due tasks should get 10.0 or higher
        self.assertGreaterEqual(
            score, 
            10.0, 
            f"Past-due task should have urgency >= 10.0, got {score}"
        )
        
        # Explanation should mention "OVERDUE"
        self.assertIn(
            "OVERDUE", 
            explanation.upper(), 
            f"Explanation should mention OVERDUE, got: {explanation}"
        )
    
    def test_circular_dependency_detection(self):
        """
        TEST 2 (REQUIRED): Circular dependencies are detected
        
        Tests that the algorithm can identify when Task A depends on Task B,
        and Task B depends on Task A (circular reference).
        """
        tasks = [
            {
                'title': 'Task A',
                'due_date': (self.today + timedelta(days=5)).isoformat(),
                'estimated_hours': 2,
                'importance': 5,
                'dependencies': [1]  # Depends on Task 1
            },
            {
                'title': 'Task B',
                'due_date': (self.today + timedelta(days=5)).isoformat(),
                'estimated_hours': 3,
                'importance': 5,
                'dependencies': [0]  # Depends on Task 0 (circular!)
            }
        ]
        
        errors = self.calculator.detect_circular_dependencies(tasks)
        
        # Should detect at least one circular dependency
        self.assertGreater(
            len(errors), 
            0, 
            "Should detect circular dependency between Task 0 and Task 1"
        )
        
        # Error message should mention both tasks
        error_text = ' '.join(errors)
        self.assertTrue(
            ('0' in error_text and '1' in error_text),
            f"Error should mention both tasks 0 and 1, got: {errors}"
        )
    
    def test_quick_win_bonus_for_short_tasks(self):
        """
        TEST 3 (REQUIRED): Short tasks receive quick win bonus
        
        Verifies that tasks under 1 hour get the maximum effort score (10.0),
        encouraging quick wins.
        """
        # Task with 0.5 hours (30 minutes)
        score, explanation = self.calculator.calculate_effort_score(0.5)
        
        # Should get perfect effort score
        self.assertEqual(
            score, 
            10.0, 
            f"Task under 1 hour should get effort score of 10.0, got {score}"
        )
        
        # Explanation should mention quick win
        self.assertIn(
            "quick win", 
            explanation.lower(),
            f"Explanation should mention 'quick win', got: {explanation}"
        )
    
    # ========================================
    # ADDITIONAL COMPREHENSIVE TESTS
    # ========================================
    
    def test_importance_validation_rejects_invalid_values(self):
        """
        TEST 4: Importance must be between 1-10
        
        Tests that invalid importance values are properly rejected.
        """
        # Test value too low
        with self.assertRaises(ValueError):
            self.calculator.calculate_importance_score(0)
        
        # Test value too high
        with self.assertRaises(ValueError):
            self.calculator.calculate_importance_score(11)
        
        # Test valid values work
        score, _ = self.calculator.calculate_importance_score(5)
        self.assertEqual(score, 5.0)
    
    def test_effort_validation_rejects_negative_hours(self):
        """
        TEST 5: Estimated hours must be positive
        
        Tests that negative or zero hours are rejected.
        """
        # Test zero hours
        with self.assertRaises(ValueError):
            self.calculator.calculate_effort_score(0)
        
        # Test negative hours
        with self.assertRaises(ValueError):
            self.calculator.calculate_effort_score(-5)
    
    def test_urgency_scoring_curve(self):
        """
        TEST 6: Urgency follows exponential curve
        
        Verifies that tasks due sooner have higher urgency scores.
        """
        # Due today
        score_today, _ = self.calculator.calculate_urgency_score(
            self.today, 
            self.today
        )
        
        # Due in 7 days
        score_week, _ = self.calculator.calculate_urgency_score(
            self.today + timedelta(days=7), 
            self.today
        )
        
        # Due in 30 days
        score_month, _ = self.calculator.calculate_urgency_score(
            self.today + timedelta(days=30), 
            self.today
        )
        
        # Scores should decrease with time
        self.assertGreater(
            score_today, 
            score_week,
            "Task due today should have higher urgency than task due in 7 days"
        )
        self.assertGreater(
            score_week, 
            score_month,
            "Task due in 7 days should have higher urgency than task due in 30 days"
        )
    
    def test_dependency_scoring_increases_with_blocked_tasks(self):
        """
        TEST 7: Tasks blocking others get higher dependency scores
        
        Tests that the dependency score increases based on how many
        other tasks are blocked.
        """
        # Task that blocks no others
        tasks_no_deps = [
            {'dependencies': []},
            {'dependencies': []}
        ]
        score_none, _ = self.calculator.calculate_dependency_score([], tasks_no_deps, 0)
        
        # Task that blocks 1 other
        tasks_one_dep = [
            {'dependencies': []},
            {'dependencies': [0]}  # Task 1 depends on Task 0
        ]
        score_one, _ = self.calculator.calculate_dependency_score([], tasks_one_dep, 0)
        
        # Task that blocks 3 others
        tasks_many_deps = [
            {'dependencies': []},
            {'dependencies': [0]},
            {'dependencies': [0]},
            {'dependencies': [0]}
        ]
        score_many, _ = self.calculator.calculate_dependency_score([], tasks_many_deps, 0)
        
        # More blocked tasks = higher score
        self.assertGreater(score_one, score_none)
        self.assertGreater(score_many, score_one)
    
    def test_self_dependency_detection(self):
        """
        TEST 8: Self-dependencies are detected
        
        Tests that a task depending on itself is flagged as an error.
        """
        tasks = [
            {
                'title': 'Self-referencing task',
                'dependencies': [0]  # Task 0 depends on itself!
            }
        ]
        
        errors = self.calculator.detect_circular_dependencies(tasks)
        
        self.assertGreater(len(errors), 0, "Should detect self-dependency")
        self.assertIn("itself", errors[0].lower())
    
    def test_complete_priority_calculation(self):
        """
        TEST 9: Full priority score calculation
        
        Tests end-to-end priority calculation for a realistic task.
        """
        task = {
            'title': 'Critical bug fix',
            'due_date': (self.today + timedelta(days=1)).isoformat(),
            'estimated_hours': 2,
            'importance': 9,
            'dependencies': []
        }
        
        result = self.calculator.calculate_priority(task, [task], 0, self.today)
        
        # Should return priority_score and score_breakdown
        self.assertIn('priority_score', result)
        self.assertIn('score_breakdown', result)
        
        # Priority score should be reasonable (0-10 range after weighting)
        self.assertGreater(result['priority_score'], 0)
        self.assertLess(result['priority_score'], 12)  # Allow for slight overflow
        
        # Score breakdown should have all 4 factors
        breakdown = result['score_breakdown']
        self.assertIn('urgency', breakdown)
        self.assertIn('importance', breakdown)
        self.assertIn('effort', breakdown)
        self.assertIn('dependencies', breakdown)
        
        # Each factor should have required fields
        for factor in breakdown.values():
            self.assertIn('score', factor)
            self.assertIn('weight', factor)
            self.assertIn('contribution', factor)
            self.assertIn('explanation', factor)
    
    def test_task_analysis_with_multiple_tasks(self):
        """
        TEST 10: Analyze multiple tasks and verify sorting
        
        Tests that multiple tasks are correctly scored and sorted.
        """
        tasks = [
            {
                'title': 'Low priority',
                'due_date': (self.today + timedelta(days=30)).isoformat(),
                'estimated_hours': 10,
                'importance': 3,
                'dependencies': []
            },
            {
                'title': 'High priority',
                'due_date': (self.today + timedelta(days=1)).isoformat(),
                'estimated_hours': 1,
                'importance': 9,
                'dependencies': []
            },
            {
                'title': 'Medium priority',
                'due_date': (self.today + timedelta(days=7)).isoformat(),
                'estimated_hours': 4,
                'importance': 6,
                'dependencies': []
            }
        ]
        
        scored_tasks, errors = self.calculator.analyze_tasks(tasks)
        
        # Should return all 3 tasks
        self.assertEqual(len(scored_tasks), 3)
        
        # No errors for valid tasks
        self.assertEqual(len(errors), 0)
        
        # Tasks should be sorted by priority (highest first)
        self.assertEqual(scored_tasks[0]['title'], 'High priority')
        self.assertEqual(scored_tasks[2]['title'], 'Low priority')
        
        # Scores should be in descending order
        for i in range(len(scored_tasks) - 1):
            self.assertGreaterEqual(
                scored_tasks[i]['priority_score'],
                scored_tasks[i + 1]['priority_score'],
                "Tasks should be sorted by descending priority score"
            )
    
    def test_missing_fields_generates_errors(self):
        """
        TEST 11: Missing required fields are caught
        
        Tests that tasks with missing required fields generate appropriate errors.
        """
        tasks = [
            {
                'title': 'Incomplete task',
                # Missing: due_date, estimated_hours, importance
                'dependencies': []
            }
        ]
        
        scored_tasks, errors = self.calculator.analyze_tasks(tasks)
        
        # Should generate errors
        self.assertGreater(
            len(errors), 
            0, 
            "Should generate errors for missing fields"
        )
        
        # No tasks should be scored
        self.assertEqual(
            len(scored_tasks), 
            0, 
            "Incomplete tasks should not be scored"
        )
    
    def test_weight_configuration(self):
        """
        TEST 12: Custom weight configuration works
        
        Tests that the algorithm can be configured with custom weights.
        """
        custom_weights = {
            'urgency': 0.10,
            'importance': 0.70,
            'effort': 0.10,
            'dependencies': 0.10
        }
        
        calculator = PriorityCalculator(weights=custom_weights)
        
        # Verify weights are set
        self.assertEqual(calculator.weights['importance'], 0.70)
        
        task = {
            'title': 'Test',
            'due_date': (self.today + timedelta(days=5)).isoformat(),
            'estimated_hours': 3,
            'importance': 10,  # Very high importance
            'dependencies': []
        }
        
        result = calculator.calculate_priority(task, [task], 0, self.today)
        
        # Importance should contribute heavily due to high weight
        importance_contribution = result['score_breakdown']['importance']['contribution']
        
        # With 70% weight and score of 10, contribution should be 7.0
        self.assertAlmostEqual(importance_contribution, 7.0, places=1)


# ========================================
# API ENDPOINT TESTS
# ========================================

class APIEndpointTests(TestCase):
    """
    Tests for API endpoints.
    """
    
    def test_analyze_endpoint_returns_sorted_tasks(self):
        """
        TEST 13: /api/tasks/analyze/ endpoint works
        
        Tests that the analyze endpoint returns properly sorted tasks.
        """
        from django.urls import reverse
        import json
        
        url = '/api/tasks/analyze/'
        
        data = {
            'tasks': [
                {
                    'title': 'Task 1',
                    'due_date': (date.today() + timedelta(days=10)).isoformat(),
                    'estimated_hours': 5,
                    'importance': 5,
                    'dependencies': []
                },
                {
                    'title': 'Task 2',
                    'due_date': (date.today() + timedelta(days=1)).isoformat(),
                    'estimated_hours': 2,
                    'importance': 9,
                    'dependencies': []
                }
            ]
        }
        
        response = self.client.post(
            url, 
            data=json.dumps(data),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 200)
        
        result = response.json()
        self.assertIn('tasks', result)
        self.assertEqual(len(result['tasks']), 2)
        
        # First task should have higher priority
        self.assertEqual(result['tasks'][0]['title'], 'Task 2')
    
    def test_suggest_endpoint_returns_top_3(self):
        """
        TEST 14: /api/tasks/suggest/ endpoint works
        
        Tests that the suggest endpoint returns top 3 recommendations.
        """
        import json
        
        url = '/api/tasks/suggest/'
        
        data = {
            'tasks': [
                {
                    'title': f'Task {i}',
                    'due_date': (date.today() + timedelta(days=i*2)).isoformat(),
                    'estimated_hours': 3,
                    'importance': 10 - i,
                    'dependencies': []
                }
                for i in range(5)
            ]
        }
        
        response = self.client.post(
            url,
            data=json.dumps(data),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 200)
        
        result = response.json()
        self.assertIn('suggestions', result)
        
        # Should return maximum 3 suggestions
        self.assertLessEqual(len(result['suggestions']), 3)
        
        # Each suggestion should have required fields
        for suggestion in result['suggestions']:
            self.assertIn('rank', suggestion)
            self.assertIn('recommendation', suggestion)
            self.assertIn('next_action', suggestion)
    
    def test_empty_task_list_returns_error(self):
        """
        TEST 15: Empty task list returns appropriate error
        
        Tests error handling for empty input.
        """
        import json
        
        url = '/api/tasks/analyze/'
        
        response = self.client.post(
            url,
            data=json.dumps({'tasks': []}),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 400)
        
        result = response.json()
        self.assertIn('error', result)

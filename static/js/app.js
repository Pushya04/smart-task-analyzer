/**
 * SMART TASK ANALYZER - Frontend Application
 * Handles task management, API communication, and UI interactions
 */

// ============================================
// AUTHENTICATION FUNCTIONS
// ============================================

// Check if user is logged in
function isAuthenticated() {
    return localStorage.getItem('authToken') !== null;
}

// Get auth token
function getAuthToken() {
    return localStorage.getItem('authToken');
}

// Get current user
function getCurrentUser() {
    const userStr = localStorage.getItem('currentUser');
    return userStr ? JSON.parse(userStr) : null;
}

// Logout function
async function logout() {
    const token = getAuthToken();
    
    if (token) {
        try {
            await fetch('/api/auth/logout/', {
                method: 'POST',
                headers: {
                    'Authorization': `Token ${token}`,
                    'Content-Type': 'application/json'
                }
            });
        } catch (error) {
            console.error('Logout error:', error);
        }
    }
    
    // Clear local storage
    localStorage.removeItem('authToken');
    localStorage.removeItem('currentUser');
    
    // Redirect to home
    window.location.reload();
}

// Update UI based on auth state
function updateAuthUI() {
    const authButtons = document.getElementById('auth-buttons');
    const userMenu = document.getElementById('user-menu');
    const usernameDisplay = document.getElementById('username-display');
    const userGreeting = document.getElementById('user-greeting');
    
    if (isAuthenticated()) {
        const user = getCurrentUser();
        
        // Hide auth buttons, show user menu
        if (authButtons) authButtons.style.display = 'none';
        if (userMenu) userMenu.style.display = 'flex';
        if (usernameDisplay) usernameDisplay.textContent = `👤 ${user.username}`;
        if (userGreeting) userGreeting.textContent = `Welcome back, ${user.username}!`;
    } else {
        // Show auth buttons, hide user menu
        if (authButtons) authButtons.style.display = 'flex';
        if (userMenu) userMenu.style.display = 'none';
        if (userGreeting) userGreeting.textContent = 'Intelligent Priority-Based Task Management';
    }
}

// ============================================
// STATE MANAGEMENT
// ============================================

const state = {
    tasks: [],
    analyzedTasks: [],
    suggestions: [],
    currentStrategy: 'smart-balance'
};

// ============================================
// SORTING STRATEGIES
// ============================================

const STRATEGIES = {
    'smart-balance': {
        name: 'Smart Balance',
        description: 'Balanced approach considering all factors equally',
        weights: {
            urgency: 0.35,
            importance: 0.30,
            effort: 0.15,
            dependencies: 0.20
        }
    },
    'fastest-wins': {
        name: 'Fastest Wins',
        description: 'Prioritize low-effort tasks for quick completions',
        weights: {
            urgency: 0.15,
            importance: 0.15,
            effort: 0.60,  // Emphasize low effort
            dependencies: 0.10
        }
    },
    'high-impact': {
        name: 'High Impact',
        description: 'Focus on importance above all else',
        weights: {
            urgency: 0.10,
            importance: 0.70,  // Emphasize importance
            effort: 0.05,
            dependencies: 0.15
        }
    },
    'deadline-driven': {
        name: 'Deadline Driven',
        description: 'Urgency first - tackle approaching deadlines',
        weights: {
            urgency: 0.70,  // Emphasize urgency
            importance: 0.15,
            effort: 0.05,
            dependencies: 0.10
        }
    }
};

// ============================================
// API COMMUNICATION
// ============================================

const API = {
    baseURL: '/api',

    async analyzeTasks(tasks, weights = null) {
        const headers = {
            'Content-Type': 'application/json',
        };

        // Add auth token if available
        const token = getAuthToken();
        if (token) {
            headers['Authorization'] = `Token ${token}`;
        }

        const response = await fetch(`${this.baseURL}/tasks/analyze/`, {
            method: 'POST',
            headers: headers,
            body: JSON.stringify({ tasks, weights })
        });

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.error || 'Failed to analyze tasks');
        }

        return await response.json();
    },

    async getSuggestions(tasks, weights = null) {
        const headers = {
            'Content-Type': 'application/json',
        };

        // Add auth token if available
        const token = getAuthToken();
        if (token) {
            headers['Authorization'] = `Token ${token}`;
        }

        const response = await fetch(`${this.baseURL}/tasks/suggest/`, {
            method: 'POST',
            headers: headers,
            body: JSON.stringify({ tasks, weights })
        });

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.error || 'Failed to get suggestions');
        }

        return await response.json();
    }
};

// ============================================
// UI COMPONENTS
// ============================================

const UI = {
    // Show toast notification
    showToast(message, type = 'success') {
        const container = document.getElementById('toast-container');
        const toast = document.createElement('div');
        toast.className = `toast toast-${type}`;

        const icons = {
            success: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M22 11.08V12a10 10 0 11-5.93-9.14"></path><polyline points="22 4 12 14.01 9 11.01"></polyline></svg>',
            error: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"></circle><line x1="15" y1="9" x2="9" y2="15"></line><line x1="9" y1="9" x2="15" y2="15"></line></svg>',
            warning: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M10.29 3.86L1.82 18a2 2 0 001.71 3h16.94a2 2 0 001.71-3L13.71 3.86a2 2 0 00-3.42 0z"></path><line x1="12" y1="9" x2="12" y2="13"></line><line x1="12" y1="17" x2="12.01" y2="17"></line></svg>'
        };

        toast.innerHTML = `
            <div class="toast-icon" style="color: var(--color-${type})">${icons[type]}</div>
            <div class="toast-message">${message}</div>
        `;

        container.appendChild(toast);

        setTimeout(() => {
            toast.style.animation = 'toastSlide 0.3s ease-out reverse';
            setTimeout(() => toast.remove(), 300);
        }, 3000);
    },

    // Update header stats
    updateStats() {
        const totalTasksEl = document.getElementById('total-tasks');
        const avgScoreEl = document.getElementById('avg-score');
        
        if (!totalTasksEl || !avgScoreEl) return;

        const totalTasks = state.tasks.length;
        const avgScore = state.analyzedTasks.length > 0
            ? (state.analyzedTasks.reduce((sum, t) => sum + t.priority_score, 0) / state.analyzedTasks.length).toFixed(1)
            : '-';

        totalTasksEl.textContent = totalTasks;
        avgScoreEl.textContent = avgScore;
    },

    // Render task list
    renderTaskList() {
        const container = document.getElementById('tasks-list');

        if (state.tasks.length === 0) {
            container.innerHTML = '';
            return;
        }

        container.innerHTML = state.tasks.map((task, index) => `
            <div class="task-item" data-id="${task.id}">
                <div class="task-drag-handle" style="cursor: grab; padding: 0.5rem; color: var(--text-secondary); display: flex; align-items: center;">
                    <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2">
                        <line x1="8" y1="6" x2="21" y2="6"></line>
                        <line x1="8" y1="12" x2="21" y2="12"></line>
                        <line x1="8" y1="18" x2="21" y2="18"></line>
                        <line x1="3" y1="6" x2="3.01" y2="6"></line>
                        <line x1="3" y1="12" x2="3.01" y2="12"></line>
                        <line x1="3" y1="18" x2="3.01" y2="18"></line>
                    </svg>
                </div>
                <div class="task-info">
                    <div class="task-title">${task.title}</div>
                    <div class="task-details">
                        <span class="task-detail">
                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                                <rect x="3" y="4" width="18" height="18" rx="2" ry="2"></rect>
                                <line x1="16" y1="2" x2="16" y2="6"></line>
                                <line x1="8" y1="2" x2="8" y2="6"></line>
                                <line x1="3" y1="10" x2="21" y2="10"></line>
                            </svg>
                            ${task.due_date}
                        </span>
                        <span class="task-detail">
                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                                <circle cx="12" cy="12" r="10"></circle>
                                <polyline points="12 6 12 12 16 14"></polyline>
                            </svg>
                            ${task.estimated_hours}h
                        </span>
                        <span class="task-detail">
                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                                <circle cx="12" cy="12" r="10"></circle>
                                <line x1="12" y1="16" x2="12" y2="12"></line>
                                <line x1="12" y1="8" x2="12.01" y2="8"></line>
                            </svg>
                            Importance: ${task.importance}/10
                        </span>
                    </div>
                </div>
                <button class="btn-delete" onclick="TaskManager.deleteTask(${index})" title="Delete task">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <polyline points="3 6 5 6 21 6"></polyline>
                        <path d="M19 6v14a2 2 0 01-2 2H7a2 2 0 01-2-2V6m3 0V4a2 2 0 012-2h4a2 2 0 012 2v2"></path>
                    </svg>
                </button>
            </div>
        `).join('');

        // Initialize Sortable
        if (typeof Sortable !== 'undefined') {
            new Sortable(container, {
                animation: 150,
                handle: '.task-drag-handle',
                ghostClass: 'sortable-ghost',
                onEnd: function (evt) {
                    const itemEl = evt.item;
                    const newIndex = evt.newIndex;
                    const oldIndex = evt.oldIndex;
                    
                    if (newIndex === oldIndex) return;

                    // Update local state
                    const movedTask = state.tasks.splice(oldIndex, 1)[0];
                    state.tasks.splice(newIndex, 0, movedTask);
                    
                    // Get new order of IDs
                    const taskIds = state.tasks.map(t => t.id).filter(id => id); // Filter out undefined IDs (demo tasks)
                    
                    // Persist to backend if authenticated
                    if (isAuthenticated() && taskIds.length > 0) {
                        TaskManager.reorderTasks(taskIds);
                    }
                }
            });
        }

        // Update button states
        const hasTasksbuttons = state.tasks.length > 0;
        const analyzeBtn = document.getElementById('analyze-btn');
        const suggestBtn = document.getElementById('suggest-btn');
        
        if (analyzeBtn) analyzeBtn.disabled = !hasTasksbuttons;
        if (suggestBtn) suggestBtn.disabled = !hasTasksbuttons;
    },

    // Render analyzed tasks
    renderAnalyzedTasks(data) {
        const container = document.getElementById('analyzed-tasks');
        const section = document.getElementById('analysis-results');
        const resultsSection = document.getElementById('results-section');

        if (data.tasks.length === 0) {
            section.classList.add('hidden');
            return;
        }

        resultsSection.classList.remove('hidden');
        section.classList.remove('hidden');

        container.innerHTML = data.tasks.map((task, index) => `
            <div class="analyzed-task">
                <div class="task-header">
                    <div>
                        <div class="task-rank">#${index + 1}</div>
                        <div class="task-title" style="margin-top: 1rem;">${task.title}</div>
                        <div class="task-details" style="margin-top: 0.5rem;">
                            <span class="task-detail">Due: ${task.due_date}</span>
                            <span class="task-detail">${task.estimated_hours}h</span>
                            <span class="task-detail">Importance: ${task.importance}/10</span>
                        </div>
                    </div>
                    <div class="priority-score">
                        <span class="score-value">${task.priority_score}</span>
                        <span class="score-label">Priority Score</span>
                    </div>
                </div>
                
                <div class="score-breakdown">
                    ${Object.entries(task.score_breakdown).map(([key, value]) => `
                        <div class="score-factor">
                            <div class="factor-name">${key}</div>
                            <div class="factor-score">${value.contribution.toFixed(2)}</div>
                            <div class="factor-explanation">${value.explanation}</div>
                        </div>
                    `).join('')}
                </div>
            </div>
        `).join('');

        // Show errors if any
        if (data.errors && data.errors.length > 0) {
            data.errors.forEach(error => {
                UI.showToast(error, 'warning');
            });
        }

        // Scroll to results
        section.scrollIntoView({ behavior: 'smooth', block: 'start' });
    },

    // Render suggestions
    renderSuggestions(data) {
        const container = document.getElementById('suggestions-list');
        const section = document.getElementById('suggestions-results');
        const resultsSection = document.getElementById('results-section');

        if (data.suggestions.length === 0) {
            section.classList.add('hidden');
            return;
        }

        resultsSection.classList.remove('hidden');
        section.classList.remove('hidden');

        container.innerHTML = data.suggestions.map(suggestion => `
            <div class="suggestion-card">
                <div class="suggestion-header">
                    <div class="rank-badge">${suggestion.rank}</div>
                    <div class="recommendation-text">${suggestion.recommendation}</div>
                </div>
                
                <div class="task-details" style="margin-bottom: 1rem;">
                    <span class="task-detail">
                        <strong>${suggestion.task.title}</strong>
                    </span>
                    <span class="task-detail">Due: ${suggestion.task.due_date}</span>
                    <span class="task-detail">${suggestion.task.estimated_hours}h</span>
                    <span class="task-detail">Score: ${suggestion.task.priority_score}</span>
                </div>
                
                <div class="next-action">
                    <div class="next-action-label">Next Action</div>
                    <div class="next-action-text">${suggestion.next_action}</div>
                </div>
                
                <div class="score-breakdown" style="margin-top: 1.5rem;">
                    ${Object.entries(suggestion.key_factors).map(([key, explanation]) => `
                        <div class="score-factor">
                            <div class="factor-name">${key}</div>
                            <div class="factor-explanation">${explanation}</div>
                        </div>
                    `).join('')}
                </div>
            </div>
        `).join('');

        // Show errors if any
        if (data.errors && data.errors.length > 0) {
            data.errors.forEach(error => {
                UI.showToast(error, 'warning');
            });
        }

        // Scroll to results
        section.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
};

// ============================================
// TASK MANAGEMENT
// ============================================

const TaskManager = {
    addTask(task) {
        state.tasks.push(task);
        UI.renderTaskList();
        UI.updateStats();
        UI.showToast('Task added successfully!');
    },

    deleteTask(index) {
        const task = state.tasks[index];
        state.tasks.splice(index, 1);
        UI.renderTaskList();
        UI.updateStats();
        UI.showToast(`Deleted: ${task.title}`, 'warning');
    },

    clearAll() {
        if (state.tasks.length === 0) {
            UI.showToast('No tasks to clear', 'warning');
            return;
        }

        if (confirm('Are you sure you want to clear all tasks?')) {
            state.tasks = [];
            state.analyzedTasks = [];
            state.suggestions = [];

            UI.renderTaskList();
            UI.updateStats();

            document.getElementById('results-section').classList.add('hidden');
            document.getElementById('analysis-results').classList.add('hidden');
            document.getElementById('suggestions-results').classList.add('hidden');

            UI.showToast('All tasks cleared', 'success');
        }
    },

    async analyzeTasks() {
        if (state.tasks.length === 0) {
            UI.showToast('Please add some tasks first', 'warning');
            return;
        }

        const btn = document.getElementById('analyze-btn');
        const originalText = btn.innerHTML;
        btn.innerHTML = '<svg class="spinner" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"></circle></svg> Analyzing...';
        btn.disabled = true;

        try {
            // Get weights from selected strategy
            const weights = STRATEGIES[state.currentStrategy].weights;
            const data = await API.analyzeTasks(state.tasks, weights);
            state.analyzedTasks = data.tasks;
            UI.renderAnalyzedTasks(data);
            UI.updateStats();
            UI.showToast(`Successfully analyzed ${data.total_tasks} tasks using ${STRATEGIES[state.currentStrategy].name}!`);
        } catch (error) {
            UI.showToast(error.message, 'error');
        } finally {
            btn.innerHTML = originalText;
            btn.disabled = false;
        }
    },

    async getSuggestions() {
        if (state.tasks.length === 0) {
            UI.showToast('Please add some tasks first', 'warning');
            return;
        }

        const btn = document.getElementById('suggest-btn');
        const originalText = btn.innerHTML;
        btn.innerHTML = '<svg class="spinner" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"></circle></svg> Getting suggestions...';
        btn.disabled = true;

        try {
            // Get weights from selected strategy
            const weights = STRATEGIES[state.currentStrategy].weights;
            const data = await API.getSuggestions(state.tasks, weights);
            state.suggestions = data.suggestions;
            UI.renderSuggestions(data);
            UI.showToast(`Got ${data.suggestions.length} recommendations using ${STRATEGIES[state.currentStrategy].name}!`);
        } catch (error) {
            UI.showToast(error.message, 'error');
        } finally {
            btn.innerHTML = originalText;
            btn.disabled = false;
        }
    },

    async reorderTasks(taskIds) {
        try {
            const token = getAuthToken();
            if (!token) return;

            const response = await fetch('/api/tasks/reorder/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'Authorization': `Token ${token}`
                },
                body: JSON.stringify({ task_ids: taskIds })
            });

            if (!response.ok) {
                throw new Error('Failed to save new order');
            }
            
            // Optional: Show subtle feedback
            UI.showToast('Order saved', 'success');
        } catch (error) {
            console.error('Reorder error:', error);
            UI.showToast('Failed to save order', 'error');
        }
    }
};

// ============================================
// FORM HANDLING
// ============================================

const FormHandler = {
    init() {
        const form = document.getElementById('task-form');
        const importanceSlider = document.getElementById('task-importance');
        const importanceValue = document.getElementById('importance-value');

        if (!form || !importanceSlider || !importanceValue) return;

        // Update importance badge
        importanceSlider.addEventListener('input', (e) => {
            importanceValue.textContent = e.target.value;
        });

        // Handle form submission
        form.addEventListener('submit', (e) => {
            e.preventDefault();

            const task = {
                title: document.getElementById('task-title').value.trim(),
                due_date: document.getElementById('task-due-date').value,
                estimated_hours: parseFloat(document.getElementById('task-hours').value),
                importance: parseInt(document.getElementById('task-importance').value),
                dependencies: []
            };

            // Validate
            if (!task.title || !task.due_date || !task.estimated_hours) {
                UI.showToast('Please fill in all fields', 'error');
                return;
            }

            if (task.estimated_hours <= 0) {
                UI.showToast('Estimated hours must be greater than 0', 'error');
                return;
            }

            TaskManager.addTask(task);
            form.reset();
            importanceSlider.value = 5;
            importanceValue.textContent = '5';
        });
    }
};

// ============================================
// INITIALIZATION
// ============================================

document.addEventListener('DOMContentLoaded', () => {
    // Initialize auth UI
    updateAuthUI();
    
    // Add logout button listener
    const logoutBtn = document.getElementById('logout-btn');
    if (logoutBtn) {
        logoutBtn.addEventListener('click', logout);
    }

    // Initialize form handler
    FormHandler.init();

    // Set up button event listeners
    const analyzeBtn = document.getElementById('analyze-btn');
    if (analyzeBtn) {
        analyzeBtn.addEventListener('click', () => {
            TaskManager.analyzeTasks();
        });
    }

    const suggestBtn = document.getElementById('suggest-btn');
    if (suggestBtn) {
        suggestBtn.addEventListener('click', () => {
            TaskManager.getSuggestions();
        });
    }

    const clearBtn = document.getElementById('clear-btn');
    if (clearBtn) {
        clearBtn.addEventListener('click', () => {
            TaskManager.clearAll();
        });
    }

    // Theme toggle handler
    const themeToggle = document.getElementById('theme-toggle');
    const themeIconDark = document.getElementById('theme-icon-dark');
    const themeIconLight = document.getElementById('theme-icon-light');
    
    // Load theme from localStorage or default to dark
    const savedTheme = localStorage.getItem('theme') || 'dark';
    document.documentElement.setAttribute('data-theme', savedTheme);
    
    // Update icon based on current theme
    if (savedTheme === 'light') {
        themeIconDark.classList.add('hidden');
        themeIconLight.classList.remove('hidden');
    }
    
    themeToggle.addEventListener('click', () => {
        const currentTheme = document.documentElement.getAttribute('data-theme');
        const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
        
        // Update theme
        document.documentElement.setAttribute('data-theme', newTheme);
        localStorage.setItem('theme', newTheme);
        
        // Toggle icons
        themeIconDark.classList.toggle('hidden');
        themeIconLight.classList.toggle('hidden');
        
        // Show notification
        UI.showToast(`Switched to ${newTheme} mode`, 'success');
    });

    // Strategy selector handler
    const strategySelector = document.getElementById('strategy-selector');
    if (strategySelector) {
        strategySelector.addEventListener('change', (e) => {
            state.currentStrategy = e.target.value;
            const strategy = STRATEGIES[e.target.value];
            document.getElementById('strategy-desc').textContent = strategy.description;
            UI.showToast(`Switched to ${strategy.name} strategy`, 'success');
        });
    }

    // Set minimum date to today
    const dateInput = document.getElementById('task-due-date');
    if (dateInput) {
        const today = new Date().toISOString().split('T')[0];
        dateInput.setAttribute('min', today);
    }

    // Add some sample tasks for demo with DYNAMIC DATES
    const todayDate = new Date();
    
    // Helper function to format date as YYYY-MM-DD
    const formatDate = (date) => date.toISOString().split('T')[0];
    
    // Calculate dynamic dates
    const tomorrow = new Date(todayDate);
    tomorrow.setDate(todayDate.getDate() + 1);
    
    const in2Days = new Date(todayDate);
    in2Days.setDate(todayDate.getDate() + 2);
    
    const in3Days = new Date(todayDate);
    in3Days.setDate(todayDate.getDate() + 3);
    
    const in9Days = new Date(todayDate);
    in9Days.setDate(todayDate.getDate() + 9);
    
    const sampleTasks = [
        {
            title: "Fix critical login bug",
            due_date: formatDate(tomorrow),  // Due tomorrow (always urgent!)
            estimated_hours: 2,
            importance: 9,
            dependencies: []
        },
        {
            title: "Update user documentation",
            due_date: formatDate(in9Days),  // Due in 9 days (lower urgency)
            estimated_hours: 4,
            importance: 5,
            dependencies: []
        },
        {
            title: "Refactor authentication module",
            due_date: formatDate(in3Days),  // Due in 3 days (medium urgency)
            estimated_hours: 8,
            importance: 7,
            dependencies: []
        },
        {
            title: "Write unit tests",
            due_date: formatDate(in2Days),  // Due in 2 days (high urgency)
            estimated_hours: 3,
            importance: 8,
            dependencies: []
        }
    ];

    // Auto-load sample tasks after a brief delay
    setTimeout(() => {
        sampleTasks.forEach(task => {
            state.tasks.push(task);
        });
        UI.renderTaskList();
        UI.updateStats();
        UI.showToast('Sample tasks loaded! Try analyzing them.', 'success');
    }, 500);

    console.log('✓ Smart Task Analyzer initialized');
});

// Expose TaskManager globally for inline event handlers
window.TaskManager = TaskManager;

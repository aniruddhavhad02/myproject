// Cherish Cloud - Main JavaScript

class CherishCloud {
    constructor() {
        this.apiBase = '/api';
        this.token = localStorage.getItem('token');
        this.currentUser = null;
        this.memories = [];
        this.isRecording = false;
        this.mediaRecorder = null;
        this.audioChunks = [];
        
        this.init();
    }

    async init() {
        this.bindEvents();
        await this.checkAuth();
    }

    bindEvents() {
        // Authentication
        document.getElementById('login-tab').addEventListener('click', () => this.switchAuthTab('login'));
        document.getElementById('register-tab').addEventListener('click', () => this.switchAuthTab('register'));
        document.getElementById('login-form').addEventListener('submit', (e) => this.handleLogin(e));
        document.getElementById('register-form').addEventListener('submit', (e) => this.handleRegister(e));
        document.getElementById('logout-btn').addEventListener('click', () => this.logout());

        // Navigation
        document.getElementById('nav-memories').addEventListener('click', () => this.showView('memories'));
        document.getElementById('nav-analytics').addEventListener('click', () => this.showView('analytics'));
        document.getElementById('nav-search').addEventListener('click', () => this.showView('search'));

        // Memory actions
        document.getElementById('add-text-memory').addEventListener('click', () => this.showMemoryModal());
        document.getElementById('add-voice-memory').addEventListener('click', () => this.showVoiceModal());
        document.getElementById('memory-form').addEventListener('submit', (e) => this.handleMemorySubmit(e));

        // Voice recording
        document.getElementById('record-btn').addEventListener('click', () => this.startRecording());
        document.getElementById('stop-record-btn').addEventListener('click', () => this.stopRecording());
        document.getElementById('re-record-btn').addEventListener('click', () => this.resetRecording());
        document.getElementById('save-voice-btn').addEventListener('click', () => this.saveVoiceMemory());

        // Search
        document.getElementById('search-btn').addEventListener('click', () => this.performSearch());
        document.getElementById('search-query').addEventListener('keypress', (e) => {
            if (e.key === 'Enter') this.performSearch();
        });

        // Modal controls
        document.querySelectorAll('.modal-close, .modal-cancel').forEach(btn => {
            btn.addEventListener('click', () => this.closeModals());
        });

        // Click outside modal to close
        document.querySelectorAll('.modal').forEach(modal => {
            modal.addEventListener('click', (e) => {
                if (e.target === modal) this.closeModals();
            });
        });

        // Empty state button
        document.querySelector('.empty-state button').addEventListener('click', () => this.showMemoryModal());
    }

    async checkAuth() {
        this.showLoading();
        
        if (!this.token) {
            this.showAuth();
            return;
        }

        try {
            const response = await this.apiCall('GET', '/auth/me');
            this.currentUser = response;
            this.showApp();
            await this.loadDashboard();
        } catch (error) {
            console.error('Auth check failed:', error);
            this.token = null;
            localStorage.removeItem('token');
            this.showAuth();
        }
    }

    switchAuthTab(tab) {
        const loginTab = document.getElementById('login-tab');
        const registerTab = document.getElementById('register-tab');
        const loginForm = document.getElementById('login-form');
        const registerForm = document.getElementById('register-form');

        if (tab === 'login') {
            loginTab.classList.add('active');
            registerTab.classList.remove('active');
            loginForm.classList.remove('hidden');
            registerForm.classList.add('hidden');
        } else {
            loginTab.classList.remove('active');
            registerTab.classList.add('active');
            loginForm.classList.add('hidden');
            registerForm.classList.remove('hidden');
        }
    }

    async handleLogin(e) {
        e.preventDefault();
        const username = document.getElementById('login-username').value;
        const password = document.getElementById('login-password').value;

        try {
            const response = await this.apiCall('POST', '/auth/login', {
                username,
                password
            });

            this.token = response.access_token;
            localStorage.setItem('token', this.token);
            
            this.showToast('Welcome back!', 'success');
            await this.checkAuth();
        } catch (error) {
            this.showToast(error.message || 'Login failed', 'error');
        }
    }

    async handleRegister(e) {
        e.preventDefault();
        const username = document.getElementById('register-username').value;
        const email = document.getElementById('register-email').value;
        const password = document.getElementById('register-password').value;
        const fullName = document.getElementById('register-fullname').value;

        try {
            await this.apiCall('POST','/auth/register', {
                username,
                email,
                password,
                full_name: fullName
            });

            this.showToast('Account created successfully! Please sign in.', 'success');
            this.switchAuthTab('login');
        } catch (error) {
            this.showToast(error.message || 'Registration failed', 'error');
        }
    }

    logout() {
        this.token = null;
        this.currentUser = null;
        localStorage.removeItem('token');
        this.showAuth();
        this.showToast('Logged out successfully', 'success');
    }

    showView(viewName) {
        // Update navigation
        document.querySelectorAll('.nav-item').forEach(item => {
            item.classList.remove('active');
        });
        document.getElementById(`nav-${viewName}`).classList.add('active');

        // Show view
        document.querySelectorAll('.view').forEach(view => {
            view.classList.remove('active');
        });
        document.getElementById(`${viewName}-view`).classList.add('active');

        // Load view data
        if (viewName === 'memories') {
            this.loadMemories();
        } else if (viewName === 'analytics') {
            this.loadAnalytics();
        }
    }

    async loadDashboard() {
        document.getElementById('user-name').textContent = `Welcome, ${this.currentUser.full_name || this.currentUser.username}!`;
        await this.loadMemories();
        await this.loadAnalytics();
    }

    async loadMemories() {
        try {
            const response = await this.apiCall('POST', '/memories/search', {
                limit: 20,
                offset: 0
            });

            this.memories = response.results;
            this.renderMemories();
        } catch (error) {
            console.error('Failed to load memories:', error);
            this.showToast('Failed to load memories', 'error');
        }
    }

    renderMemories() {
        const grid = document.getElementById('memories-grid');
        
        if (this.memories.length === 0) {
            grid.innerHTML = `
                <div class="empty-state">
                    <i class="fas fa-heart fa-3x"></i>
                    <h3>No memories yet</h3>
                    <p>Start creating your first memory to begin your journey</p>
                    <button class="btn-primary" onclick="app.showMemoryModal()">Create First Memory</button>
                </div>
            `;
            return;
        }

        grid.innerHTML = this.memories.map(memory => `
            <div class="memory-card" onclick="app.viewMemory('${memory.id}')">
                <div class="memory-header">
                    <div>
                        <div class="memory-title">${this.escapeHtml(memory.title)}</div>
                        ${memory.primary_emotion ? `<span class="memory-emotion emotion-${memory.primary_emotion}">${memory.primary_emotion}</span>` : ''}
                    </div>
                    <div class="memory-actions" onclick="event.stopPropagation()">
                        <button class="action-btn action-edit" onclick="app.editMemory('${memory.id}')">
                            <i class="fas fa-edit"></i>
                        </button>
                        <button class="action-btn action-delete" onclick="app.deleteMemory('${memory.id}')">
                            <i class="fas fa-trash"></i>
                        </button>
                    </div>
                </div>
                <div class="memory-content">${this.escapeHtml(memory.content)}</div>
                <div class="memory-meta">
                    <div class="memory-date">
                        <i class="fas fa-calendar"></i>
                        ${this.formatDate(memory.memory_date)}
                    </div>
                    ${memory.location ? `<div><i class="fas fa-map-marker-alt"></i> ${this.escapeHtml(memory.location)}</div>` : ''}
                </div>
                ${memory.tags && memory.tags.length > 0 ? `
                    <div class="memory-tags">
                        ${memory.tags.map(tag => `<span class="memory-tag">${this.escapeHtml(tag)}</span>`).join('')}
                    </div>
                ` : ''}
            </div>
        `).join('');
    }

    async loadAnalytics() {
        try {
            const stats = await this.apiCall('GET', '/statistics');
            this.renderAnalytics(stats);
        } catch (error) {
            console.error('Failed to load analytics:', error);
        }
    }

    renderAnalytics(stats) {
        document.getElementById('total-memories').textContent = stats.total_memories || 0;
        document.getElementById('voice-memories').textContent = stats.voice_memories || 0;
        document.getElementById('recent-memories').textContent = stats.recent_memories_week || 0;
        
        // Calculate positive memories
        const positiveEmotions = ['joy', 'trust', 'surprise', 'anticipation'];
        const positiveCount = Object.entries(stats.emotion_distribution || {})
            .filter(([emotion]) => positiveEmotions.includes(emotion))
            .reduce((sum, [, count]) => sum + count, 0);
        document.getElementById('positive-memories').textContent = positiveCount;

        // Render emotion chart (simplified)
        const chartContainer = document.getElementById('emotion-chart-container');
        if (stats.average_emotions && Object.keys(stats.average_emotions).length > 0) {
            chartContainer.innerHTML = this.renderEmotionChart(stats.average_emotions);
        } else {
            chartContainer.innerHTML = '<p>No emotional data available yet</p>';
        }
    }

    renderEmotionChart(emotions) {
        const emotionColors = {
            joy: '#f6ad55',
            sadness: '#4299e1', 
            anger: '#f56565',
            fear: '#48bb78',
            surprise: '#ed8936',
            disgust: '#9f7aea',
            trust: '#38b2ac',
            anticipation: '#ec4899'
        };

        const maxValue = Math.max(...Object.values(emotions));
        
        return `
            <div style="display: flex; flex-direction: column; gap: 12px;">
                ${Object.entries(emotions).map(([emotion, value]) => `
                    <div style="display: flex; align-items: center; gap: 12px;">
                        <div style="width: 100px; text-transform: capitalize; font-size: 0.9rem;">${emotion}</div>
                        <div style="flex: 1; background: #f7fafc; height: 20px; border-radius: 10px; overflow: hidden;">
                            <div style="width: ${(value / maxValue * 100)}%; height: 100%; background: ${emotionColors[emotion]}; transition: width 0.3s ease;"></div>
                        </div>
                        <div style="width: 40px; text-align: right; font-size: 0.8rem; color: #718096;">${(value * 100).toFixed(1)}%</div>
                    </div>
                `).join('')}
            </div>
        `;
    }

    showMemoryModal(memoryId = null) {
        const modal = document.getElementById('memory-modal');
        const title = document.getElementById('memory-modal-title');
        const form = document.getElementById('memory-form');

        if (memoryId) {
            title.textContent = 'Edit Memory';
            // Load memory data for editing
            this.loadMemoryForEdit(memoryId);
        } else {
            title.textContent = 'Add Memory';
            form.reset();
        }

        modal.classList.add('show');
        modal.style.display = 'flex';
    }

    async handleMemorySubmit(e) {
        e.preventDefault();
        
        const title = document.getElementById('memory-title').value;
        const content = document.getElementById('memory-content').value;
        const date = document.getElementById('memory-date').value;
        const location = document.getElementById('memory-location').value;
        const tags = document.getElementById('memory-tags').value
            .split(',')
            .map(tag => tag.trim())
            .filter(tag => tag);

        try {
            const memoryData = {
                title,
                content,
                memory_date: date || null,
                location: location || null,
                tags: tags.length > 0 ? tags : null
            };

            await this.apiCall('POST', '/memories', memoryData);
            
            this.showToast('Memory saved successfully!', 'success');
            this.closeModals();
            await this.loadMemories();
        } catch (error) {
            this.showToast(error.message || 'Failed to save memory', 'error');
        }
    }

    showVoiceModal() {
        const modal = document.getElementById('voice-modal');
        modal.classList.add('show');
        modal.style.display = 'flex';
        this.resetRecording();
    }

    async startRecording() {
        try {
            const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
            this.mediaRecorder = new MediaRecorder(stream);
            this.audioChunks = [];

            this.mediaRecorder.ondataavailable = (event) => {
                this.audioChunks.push(event.data);
            };

            this.mediaRecorder.onstop = () => {
                const audioBlob = new Blob(this.audioChunks, { type: 'audio/wav' });
                const audioUrl = URL.createObjectURL(audioBlob);
                document.getElementById('recorded-audio').src = audioUrl;
                document.getElementById('voice-preview').classList.remove('hidden');
            };

            this.mediaRecorder.start();
            this.isRecording = true;

            // Update UI
            document.getElementById('record-btn').classList.add('hidden');
            document.getElementById('stop-record-btn').classList.remove('hidden');
            document.getElementById('voice-icon').classList.add('recording');
            document.getElementById('recording-status').textContent = 'Recording... Click stop when done';

        } catch (error) {
            this.showToast('Could not access microphone', 'error');
        }
    }

    stopRecording() {
        if (this.mediaRecorder && this.isRecording) {
            this.mediaRecorder.stop();
            this.mediaRecorder.stream.getTracks().forEach(track => track.stop());
            this.isRecording = false;

            // Update UI
            document.getElementById('record-btn').classList.remove('hidden');
            document.getElementById('stop-record-btn').classList.add('hidden');
            document.getElementById('voice-icon').classList.remove('recording');
            document.getElementById('recording-status').textContent = 'Recording complete';
        }
    }

    resetRecording() {
        document.getElementById('voice-preview').classList.add('hidden');
        document.getElementById('record-btn').classList.remove('hidden');
        document.getElementById('stop-record-btn').classList.add('hidden');
        document.getElementById('voice-icon').classList.remove('recording');
        document.getElementById('recording-status').textContent = 'Click to start recording';
        this.audioChunks = [];
    }

    async saveVoiceMemory() {
        if (this.audioChunks.length === 0) {
            this.showToast('No recording found', 'error');
            return;
        }

        try {
            const audioBlob = new Blob(this.audioChunks, { type: 'audio/wav' });
            const formData = new FormData();
            formData.append('audio_file', audioBlob, 'voice_memory.wav');

            const response = await fetch(`${this.apiBase}/memories/voice`, {
                method: 'POST',
                headers: {
                    'Authorization': `Bearer ${this.token}`
                },
                body: formData
            });

            if (!response.ok) {
                const error = await response.json();
                throw new Error(error.detail || 'Failed to save voice memory');
            }

            const result = await response.json();
            this.showToast('Voice memory saved and transcribed!', 'success');
            this.closeModals();
            await this.loadMemories();

        } catch (error) {
            this.showToast(error.message || 'Failed to save voice memory', 'error');
        }
    }

    async performSearch() {
        const query = document.getElementById('search-query').value;
        const emotionFilter = document.getElementById('emotion-filter').value;
        const contentTypeFilter = document.getElementById('content-type-filter').value;
        const dateFrom = document.getElementById('date-from-filter').value;
        const dateTo = document.getElementById('date-to-filter').value;

        try {
            const searchData = {
                query: query || '',
                emotion_filter: emotionFilter || null,
                content_type: contentTypeFilter || null,
                date_from: dateFrom || null,
                date_to: dateTo || null
            };

            const response = await this.apiCall('POST', '/memories/search', searchData);
            this.renderSearchResults(response.results);
        } catch (error) {
            this.showToast('Search failed', 'error');
        }
    }

    renderSearchResults(results) {
        const container = document.getElementById('search-results');
        
        if (results.length === 0) {
            container.innerHTML = '<p class="search-placeholder">No memories found matching your search</p>';
            return;
        }

        container.innerHTML = results.map(memory => `
            <div class="memory-card" onclick="app.viewMemory('${memory.id}')">
                <div class="memory-header">
                    <div>
                        <div class="memory-title">${this.escapeHtml(memory.title)}</div>
                        ${memory.primary_emotion ? `<span class="memory-emotion emotion-${memory.primary_emotion}">${memory.primary_emotion}</span>` : ''}
                    </div>
                </div>
                <div class="memory-content">${this.escapeHtml(memory.content)}</div>
                <div class="memory-meta">
                    <div class="memory-date">
                        <i class="fas fa-calendar"></i>
                        ${this.formatDate(memory.memory_date)}
                    </div>
                    ${memory.location ? `<div><i class="fas fa-map-marker-alt"></i> ${this.escapeHtml(memory.location)}</div>` : ''}
                </div>
                ${memory.tags && memory.tags.length > 0 ? `
                    <div class="memory-tags">
                        ${memory.tags.map(tag => `<span class="memory-tag">${this.escapeHtml(tag)}</span>`).join('')}
                    </div>
                ` : ''}
            </div>
        `).join('');
    }

    async deleteMemory(memoryId) {
        if (!confirm('Are you sure you want to delete this memory? This action cannot be undone.')) {
            return;
        }

        try {
            await this.apiCall('DELETE', `/memories/${memoryId}`);
            this.showToast('Memory deleted successfully', 'success');
            await this.loadMemories();
        } catch (error) {
            this.showToast('Failed to delete memory', 'error');
        }
    }

    closeModals() {
        document.querySelectorAll('.modal').forEach(modal => {
            modal.classList.remove('show');
            modal.style.display = 'none';
        });
    }

    showLoading() {
        document.getElementById('loading-screen').style.display = 'flex';
        document.getElementById('auth-modal').style.display = 'none';
        document.getElementById('main-app').classList.add('hidden');
    }

    showAuth() {
        document.getElementById('loading-screen').style.display = 'none';
        document.getElementById('auth-modal').classList.add('show');
        document.getElementById('auth-modal').style.display = 'flex';
        document.getElementById('main-app').classList.add('hidden');
    }

    showApp() {
        document.getElementById('loading-screen').style.display = 'none';
        document.getElementById('auth-modal').classList.remove('show');
        document.getElementById('auth-modal').style.display = 'none';
        document.getElementById('main-app').classList.remove('hidden');
    }

    showToast(message, type = 'info') {
        const container = document.getElementById('toast-container');
        const toast = document.createElement('div');
        toast.className = `toast ${type}`;
        
        const icons = {
            success: 'fas fa-check-circle',
            error: 'fas fa-exclamation-circle',
            warning: 'fas fa-exclamation-triangle',
            info: 'fas fa-info-circle'
        };

        toast.innerHTML = `
            <i class="toast-icon ${icons[type]}"></i>
            <span class="toast-message">${this.escapeHtml(message)}</span>
            <button class="toast-close">&times;</button>
        `;

        const closeBtn = toast.querySelector('.toast-close');
        closeBtn.addEventListener('click', () => {
            toast.remove();
        });

        container.appendChild(toast);

        // Auto remove after 5 seconds
        setTimeout(() => {
            if (toast.parentNode) {
                toast.remove();
            }
        }, 5000);
    }

    async apiCall(method, endpoint, data = null) {
        const url = `${this.apiBase}${endpoint}`;
        const options = {
            method,
            headers: {
                'Content-Type': 'application/json',
            }
        };

        if (this.token) {
            options.headers['Authorization'] = `Bearer ${this.token}`;
        }

        if (data) {
            options.body = JSON.stringify(data);
        }

        const response = await fetch(url, options);
        const responseData = await response.json();

        if (!response.ok) {
            throw new Error(responseData.detail || `API call failed: ${response.status}`);
        }

        return responseData;
    }

    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    formatDate(dateString) {
        const date = new Date(dateString);
        return date.toLocaleDateString('en-US', {
            year: 'numeric',
            month: 'short',
            day: 'numeric'
        });
    }

    viewMemory(memoryId) {
        // Placeholder for viewing individual memory details
        console.log('View memory:', memoryId);
    }

    editMemory(memoryId) {
        this.showMemoryModal(memoryId);
    }

    async loadMemoryForEdit(memoryId) {
        try {
            const memory = await this.apiCall('GET', `/memories/${memoryId}`);
            
            document.getElementById('memory-title').value = memory.title;
            document.getElementById('memory-content').value = memory.content;
            document.getElementById('memory-location').value = memory.location || '';
            document.getElementById('memory-tags').value = memory.tags ? memory.tags.join(', ') : '';
            
            if (memory.memory_date) {
                const date = new Date(memory.memory_date);
                document.getElementById('memory-date').value = date.toISOString().slice(0, 16);
            }
        } catch (error) {
            this.showToast('Failed to load memory details', 'error');
        }
    }
}

// Initialize the app
const app = new CherishCloud();

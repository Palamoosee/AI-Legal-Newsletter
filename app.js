// Configuration
const API_BASE = process.env.REACT_APP_API_URL || 'http://localhost:5000';
let currentPage = 1;
let selectedCategory = 'All';

// Initialize app
document.addEventListener('DOMContentLoaded', () => {
    loadDarkModePreference();
    loadCategories();
    loadArticles();
    setupEventListeners();
});

// Event Listeners
function setupEventListeners() {
    document.getElementById('subscribe-form').addEventListener('submit', handleSubscribe);
    
    // Category filter
    document.addEventListener('click', (e) => {
        if (e.target. classList.contains('filter-btn')) {
            e.preventDefault();
            selectedCategory = e.target.dataset. category;
            currentPage = 1;
            document.querySelectorAll('.filter-btn').forEach(btn => btn.classList.remove('active'));
            e.target.classList.add('active');
            loadArticles();
        }
    });
}

// Load categories
async function loadCategories() {
    try {
        const res = await fetch(`${API_BASE}/api/categories`);
        const data = await res.json();
        const filter = document.getElementById('categoryFilter');
        
        data.categories.forEach(cat => {
            const btn = document.createElement('a');
            btn.href = '#';
            btn.className = 'filter-btn';
            btn.dataset.category = cat;
            btn.textContent = cat;
            filter.appendChild(btn);
        });
    } catch (e) {
        console.error('Error loading categories:', e);
    }
}

// Load articles
async function loadArticles() {
    const grid = document.getElementById('articlesGrid');
    grid.innerHTML = '<div class="loading">Loading articles... </div>';
    
    try {
        const url = new URL(`${API_BASE}/api/articles`);
        url.searchParams. append('page', currentPage);
        url.searchParams.append('category', selectedCategory);
        url.searchParams.append('limit', 10);
        
        const res = await fetch(url);
        const data = await res. json();
        
        displayArticles(data.articles);
        displayPagination(data.pages, data.current_page);
    } catch (e) {
        grid.innerHTML = '<div class="error">Failed to load articles</div>';
        console.error('Error:', e);
    }
}

// Display articles
function displayArticles(articles) {
    const grid = document.getElementById('articlesGrid');
    
    if (articles.length === 0) {
        grid.innerHTML = '<p class="no-articles">No articles found</p>';
        return;
    }
    
    grid. innerHTML = articles.map(article => `
        <div class="article-card">
            <div class="article-header">
                <span class="source-badge">${article.source}</span>
                <span class="category-badge">${article.category}</span>
            </div>
            <h3><a href="${article.link}" target="_blank">${article.title}</a></h3>
            <p class="article-summary">${article.summary. substring(0, 200)}...</p>
            <div class="article-footer">
                <span class="date">${new Date(article.published).toLocaleDateString()}</span>
                <a href="${article.link}" target="_blank" class="read-more">Read More →</a>
            </div>
        </div>
    `).join('');
}

// Display pagination
function displayPagination(pages, currentPageNum) {
    const pag = document.getElementById('pagination');
    
    if (pages <= 1) {
        pag.innerHTML = '';
        return;
    }
    
    let html = '';
    if (currentPageNum > 1) {
        html += `<a href="#" onclick="goToPage(${currentPageNum - 1})">← Previous</a>`;
    }
    
    html += `<span>Page ${currentPageNum} of ${pages}</span>`;
    
    if (currentPageNum < pages) {
        html += `<a href="#" onclick="goToPage(${currentPageNum + 1})">Next →</a>`;
    }
    
    pag.innerHTML = html;
}

// Go to page
function goToPage(page) {
    currentPage = page;
    loadArticles();
}

// Subscribe
async function handleSubscribe(e) {
    e.preventDefault();
    
    const email = document.getElementById('email').value;
    const categories = Array.from(document.querySelectorAll('input[name="category"]:checked'))
        .map(el => el.value);
    
    try {
        const res = await fetch(`${API_BASE}/api/subscribe`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email, categories })
        });
        
        const data = await res.json();
        
        if (res.ok) {
            alert('✅ Successfully subscribed!');
            document.getElementById('subscribe-form').reset();
            closeSubscribeModal();
        } else {
            alert('❌ ' + (data.error || 'Subscription failed'));
        }
    } catch (e) {
        alert('Error: ' + e.message);
    }
}

// Modal functions
function openSubscribeModal() {
    document.getElementById('subscribe-modal').style.display = 'block';
}

function closeSubscribeModal() {
    document.getElementById('subscribe-modal').style.display = 'none';
}

window.onclick = function(e) {
    const modal = document.getElementById('subscribe-modal');
    if (e.target === modal) {
        modal.style.display = 'none';
    }
};

// Dark mode
function toggleDarkMode() {
    document.body.classList.toggle('dark-mode');
    localStorage.setItem('darkMode', document.body.classList.contains('dark-mode'));
}

function loadDarkModePreference() {
    if (localStorage.getItem('darkMode') === 'true') {
        document.body.classList.add('dark-mode');
    }
}
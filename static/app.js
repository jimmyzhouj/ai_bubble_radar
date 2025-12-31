/**
 * AI Bubble Radar - Frontend JavaScript (SSE Streaming Version)
 */

// DOM Elements
const scanBtn = document.getElementById('scanBtn');
const statusEl = document.getElementById('status');
const probabilitySection = document.getElementById('probability-section');
const probabilityFill = document.getElementById('probability-fill');
const probabilityValue = document.getElementById('probability-value');
const riskBadge = document.getElementById('risk-badge');
const interpretationEl = document.getElementById('interpretation');
const statsSection = document.getElementById('stats-section');
const articlesAnalyzed = document.getElementById('articles-analyzed');
const articlesSkipped = document.getElementById('articles-skipped');
const keywordsCount = document.getElementById('keywords-count');
const keywordsSection = document.getElementById('keywords-section');
const keywordsList = document.getElementById('keywords-list');
const articlesSection = document.getElementById('articles-section');
const articlesList = document.getElementById('articles-list');
const lastScanEl = document.getElementById('last-scan');

// State
let isScanning = false;
let eventSource = null;

/**
 * Run the scan using SSE (Server-Sent Events)
 */
function runScan() {
    if (isScanning) return;

    isScanning = true;
    scanBtn.disabled = true;
    scanBtn.classList.add('loading');
    scanBtn.querySelector('.btn-text').textContent = 'Scanning...';
    scanBtn.querySelector('.btn-icon').textContent = '⏳';
    statusEl.textContent = 'Starting scan...';
    statusEl.classList.remove('error');

    // Reset UI - show sections but empty them
    probabilitySection.classList.add('hidden');
    statsSection.classList.remove('hidden');
    keywordsSection.classList.add('hidden');
    articlesSection.classList.remove('hidden');

    // Clear previous results
    articlesList.innerHTML = '';
    articlesAnalyzed.textContent = '0';
    articlesSkipped.textContent = '0';
    keywordsCount.textContent = '0';

    // Create EventSource for SSE
    eventSource = new EventSource('/scan-stream');

    // Handle log events
    eventSource.addEventListener('log', (e) => {
        const data = JSON.parse(e.data);
        statusEl.textContent = data.message;
    });

    // Handle skip events (previously analyzed articles)
    eventSource.addEventListener('skip', (e) => {
        const data = JSON.parse(e.data);
        articlesSkipped.textContent = data.skipped_count;

        // Add skipped article card with full details if available
        const cardHtml = createArticleCard({
            url: data.url,
            title: data.title,
            indicator_score: data.indicator_score,
            indicator_category: data.indicator_category,
            risk_signals: data.risk_signals,
            summary: data.summary,
            is_new: false
        });
        articlesList.insertAdjacentHTML('beforeend', cardHtml);
    });

    // Handle article events (newly analyzed)
    eventSource.addEventListener('article', (e) => {
        const data = JSON.parse(e.data);
        articlesAnalyzed.textContent = data.analyzed_count;
        statusEl.textContent = `Analyzed ${data.analyzed_count}/${data.max_articles} articles...`;

        // Add article card
        const cardHtml = createArticleCard({
            url: data.url,
            title: data.title,
            relevance_score: data.relevance_score,
            risk_signals: data.risk_signals,
            summary: data.summary,
            indicator_category: data.indicator_category,
            is_new: true
        });
        articlesList.insertAdjacentHTML('beforeend', cardHtml);
    });

    // Handle final result
    eventSource.addEventListener('result', (e) => {
        const result = JSON.parse(e.data);
        displayFinalResult(result);
        finishScan('Scan complete!');
    });

    // Handle errors
    eventSource.addEventListener('error', (e) => {
        if (e.data) {
            const data = JSON.parse(e.data);
            finishScan(`Error: ${data.message}`, true);
        } else {
            finishScan('Connection error', true);
        }
    });

    // Handle connection error
    eventSource.onerror = () => {
        if (eventSource.readyState === EventSource.CLOSED) {
            // Normal close, ignore
        } else {
            finishScan('Connection lost', true);
        }
    };
}

/**
 * Finish the scan and reset button state
 */
function finishScan(message, isError = false) {
    if (eventSource) {
        eventSource.close();
        eventSource = null;
    }

    isScanning = false;
    scanBtn.disabled = false;
    scanBtn.classList.remove('loading');
    scanBtn.querySelector('.btn-text').textContent = 'Run Scan';
    scanBtn.querySelector('.btn-icon').textContent = '🔍';
    statusEl.textContent = message;
    lastScanEl.textContent = new Date().toLocaleString();

    if (isError) {
        statusEl.classList.add('error');
    }
}

/**
 * Create article card HTML
 */
function createArticleCard(article) {
    const isNew = article.is_new !== false;
    const score = article.indicator_score || article.relevance_score || 0;
    const relevanceClass = getRelevanceClass(score);
    const hasDetails = article.summary || (article.risk_signals && article.risk_signals.length > 0);

    return `
        <div class="article-card ${isNew ? '' : 'skipped'}">
            <div class="article-header">
                <div class="article-title">
                    <a href="${escapeHtml(article.url)}" target="_blank" rel="noopener">
                        ${escapeHtml(article.title || 'Untitled')}
                    </a>
                </div>
                <div class="article-badges">
                    <span class="relevance-score ${relevanceClass}">Risk: ${score}%</span>
                    ${!isNew ? '<span class="skipped-badge">Previously analyzed</span>' : ''}
                </div>
            </div>
            ${article.summary ? `<p class="article-summary">${escapeHtml(article.summary)}</p>` : ''}
            ${article.risk_signals && article.risk_signals.length > 0 ? `
                <div class="risk-signals">
                    ${article.risk_signals.map(signal =>
        `<span class="signal-tag">${escapeHtml(signal)}</span>`
    ).join('')}
                </div>
            ` : ''}
            ${article.indicator_category ? `
                <div class="indicator-category">
                    <span class="category-tag">${escapeHtml(article.indicator_category)}</span>
                </div>
            ` : ''}
        </div>
    `;
}

/**
 * Display final probability result
 */
function displayFinalResult(result) {
    // Probability section
    probabilitySection.classList.remove('hidden');

    const probability = result.bubble_probability || 0;
    probabilityFill.style.width = `${probability}%`;
    probabilityValue.textContent = `${probability}%`;

    // Update fill color based on probability
    if (probability >= 60) {
        probabilityFill.classList.add('high');
    } else {
        probabilityFill.classList.remove('high');
    }

    // Risk badge
    const riskLevel = (result.risk_level || 'noise').toLowerCase();
    riskBadge.textContent = riskLevel;
    riskBadge.className = `risk-badge ${riskLevel}`;

    // Interpretation
    interpretationEl.textContent = result.interpretation || 'No interpretation available.';

    // Update final stats
    articlesAnalyzed.textContent = result.articles_analyzed || 0;
    articlesSkipped.textContent = result.articles_skipped || 0;

    // Keywords
    if (result.keywords_used && result.keywords_used.length > 0) {
        keywordsCount.textContent = result.keywords_used.length;
        keywordsSection.classList.remove('hidden');
        keywordsList.innerHTML = result.keywords_used
            .map(kw => `<span class="keyword-tag">${escapeHtml(kw)}</span>`)
            .join('');
    }
}

/**
 * Get relevance class based on score
 */
function getRelevanceClass(score) {
    if (score >= 70) return 'high';
    if (score >= 40) return 'medium';
    return 'low';
}

/**
 * Escape HTML to prevent XSS
 */
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// Event listeners
scanBtn.addEventListener('click', runScan);

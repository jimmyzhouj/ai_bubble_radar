/**
 * AI Bubble Radar - Frontend JavaScript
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

/**
 * Run the scan
 */
async function runScan() {
    if (isScanning) return;

    isScanning = true;
    scanBtn.disabled = true;
    scanBtn.classList.add('loading');
    scanBtn.querySelector('.btn-text').textContent = 'Scanning...';
    scanBtn.querySelector('.btn-icon').textContent = '⏳';
    statusEl.textContent = 'Generating keywords and searching for articles...';
    statusEl.classList.remove('error');

    // Hide previous results
    probabilitySection.classList.add('hidden');
    statsSection.classList.add('hidden');
    keywordsSection.classList.add('hidden');
    articlesSection.classList.add('hidden');

    try {
        const response = await fetch('/run-scan', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            }
        });

        if (!response.ok) {
            throw new Error(`Scan failed: ${response.status} ${response.statusText}`);
        }

        const result = await response.json();
        displayResults(result);
        statusEl.textContent = 'Scan complete!';
        lastScanEl.textContent = new Date().toLocaleString();

    } catch (error) {
        console.error('Scan error:', error);
        statusEl.textContent = `Error: ${error.message}`;
        statusEl.classList.add('error');
    } finally {
        isScanning = false;
        scanBtn.disabled = false;
        scanBtn.classList.remove('loading');
        scanBtn.querySelector('.btn-text').textContent = 'Run Scan';
        scanBtn.querySelector('.btn-icon').textContent = '🔍';
    }
}

/**
 * Display scan results
 */
function displayResults(result) {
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

    // Stats section
    statsSection.classList.remove('hidden');
    articlesAnalyzed.textContent = result.articles_analyzed || 0;
    articlesSkipped.textContent = result.articles_skipped || 0;
    keywordsCount.textContent = (result.keywords_used || []).length;

    // Keywords section
    if (result.keywords_used && result.keywords_used.length > 0) {
        keywordsSection.classList.remove('hidden');
        keywordsList.innerHTML = result.keywords_used
            .map(kw => `<span class="keyword-tag">${escapeHtml(kw)}</span>`)
            .join('');
    }

    // Articles section
    if (result.analyses && result.analyses.length > 0) {
        articlesSection.classList.remove('hidden');
        articlesList.innerHTML = result.analyses.map(article => {
            const isNew = article.is_new !== false;
            const relevanceClass = getRelevanceClass(article.relevance_score || 0);

            return `
                <div class="article-card ${isNew ? '' : 'skipped'}">
                    <div class="article-header">
                        <div class="article-title">
                            <a href="${escapeHtml(article.url)}" target="_blank" rel="noopener">
                                ${escapeHtml(article.title || 'Untitled')}
                            </a>
                        </div>
                        ${isNew ?
                    `<span class="relevance-score ${relevanceClass}">${article.relevance_score || 0}%</span>` :
                    `<span class="skipped-badge">Previously analyzed</span>`
                }
                    </div>
                    ${isNew && article.summary ? `<p class="article-summary">${escapeHtml(article.summary)}</p>` : ''}
                    ${isNew && article.risk_signals && article.risk_signals.length > 0 ? `
                        <div class="risk-signals">
                            ${article.risk_signals.map(signal =>
                    `<span class="signal-tag">${escapeHtml(signal)}</span>`
                ).join('')}
                        </div>
                    ` : ''}
                </div>
            `;
        }).join('');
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

// ── Global State variables ──
let activeTab = 'dashboard';
let overviewData = null;
let institutionsList = [];
let activeCharts = {};
let predictTimeout = null;
let currentFilters = { year: null, state: '', min_score: 0, sort_by: 'Rank', order: 'asc' };

// ── Required Documents List (mirrors app.py) ──
const REQUIRED_DOCS = [
    "Affiliation Certificate",
    "Land Documents",
    "Building Completion Certificate",
    "Faculty Appointment Letters",
    "Lab Equipment List",
    "Library Holdings Report",
    "Audited Financial Statements",
    "NAAC/NBA Accreditation Certificate",
    "Fire Safety NOC",
    "Hostel Approval Letter",
    "Anti-Ragging Policy Document",
    "Grievance Redressal Policy",
    "UGC/AICTE Approval Letter",
    "Minority Status Certificate (if applicable)",
    "Annual Report"
];

// ── Document Matcher Mapping ──
const DOC_KEYWORDS = {
    "Affiliation Certificate": ["affiliation", "affiliate", "univ_aff"],
    "Land Documents": ["land", "deed", "property", "patta"],
    "Building Completion Certificate": ["building", "completion", "bcc", "infrastructure"],
    "Faculty Appointment Letters": ["faculty", "appointment", "staff", "teacher"],
    "Lab Equipment List": ["lab", "equipment", "laboratory", "instrument"],
    "Library Holdings Report": ["library", "book", "holding", "journal"],
    "Audited Financial Statements": ["audit", "financial", "accounts", "balance", "statement"],
    "NAAC/NBA Accreditation Certificate": ["naac", "nba", "accreditation", "certificate"],
    "Fire Safety NOC": ["fire", "safety", "noc", "fire_noc"],
    "Hostel Approval Letter": ["hostel", "accommodation", "dormitory"],
    "Anti-Ragging Policy Document": ["anti-ragging", "ragging", "anti ragging"],
    "Grievance Redressal Policy": ["grievance", "redressal", "complaint"],
    "UGC/AICTE Approval Letter": ["ugc", "aicte", "approval_letter"],
    "Minority Status Certificate (if applicable)": ["minority", "status_cert"],
    "Annual Report": ["annual", "report_annual", "yearly_rep"]
};

// ── Initialization ──
document.addEventListener('DOMContentLoaded', () => {
    // 1. Dark/Light Theme Setup
    const themeToggle = document.getElementById('theme-toggle');
    const systemThemeDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
    if (localStorage.getItem('theme') === 'dark' || (!localStorage.getItem('theme') && systemThemeDark)) {
        document.documentElement.classList.add('dark');
        themeToggle.querySelector('span').innerText = 'Light Mode';
        themeToggle.querySelector('i').className = 'bi bi-sun-fill';
    } else {
        document.documentElement.classList.remove('dark');
        themeToggle.querySelector('span').innerText = 'Dark Mode';
        themeToggle.querySelector('i').className = 'bi bi-moon-fill';
    }
    
    themeToggle.addEventListener('click', () => {
        if (document.documentElement.classList.contains('dark')) {
            document.documentElement.classList.remove('dark');
            localStorage.setItem('theme', 'light');
            themeToggle.querySelector('span').innerText = 'Dark Mode';
            themeToggle.querySelector('i').className = 'bi bi-moon-fill';
        } else {
            document.documentElement.classList.add('dark');
            localStorage.setItem('theme', 'dark');
            themeToggle.querySelector('span').innerText = 'Light Mode';
            themeToggle.querySelector('i').className = 'bi bi-sun-fill';
        }
        // Re-draw charts to adapt to dark grid lines/labels if needed
        recreateChartsForTheme();
    });

    // 2. Tab Navigation Routing
    const navItems = document.querySelectorAll('.nav-item');
    navItems.forEach(item => {
        item.addEventListener('click', (e) => {
            e.preventDefault();
            const tabName = item.getAttribute('data-tab');
            switchTab(tabName);
        });
    });

    // 3. Search Autocomplete Setup
    setupSearchAutocomplete();

    // 4. AI Predictor Sliders Listener
    setupPredictorSliders();

    // 5. Document Checklist Setup
    setupDocumentChecklist();

    // 6. Compare System dropdowns
    setupComparisonSelectors();

    // 7. Reports tab
    setupReportsTab();

    // Load initial data
    loadDashboardData();
    switchTab('dashboard');
});

// ── SPA Tab Router ──
function switchTab(tabName) {
    activeTab = tabName;
    const titles = {
        dashboard: ['Dashboard Overview', 'Real-time indicators and national education statistics database'],
        analytics:  ['Institute Analytics', 'Deep-dive audit for individual institutions'],
        predictor:  ['AI Approval Predictor', 'Simulate NIRF scores and get instant approval recommendations'],
        documents:  ['Document Checklist', 'UGC/AICTE document sufficiency checker'],
        reports:    ['Reports & Export', 'Filter, analyse and export institutional data as Excel, CSV or PDF'],
        compare:    ['Compare Matrix', 'Side-by-side benchmarking of two institutions'],
    };
    if (titles[tabName]) {
        document.getElementById('panel-title').innerText  = titles[tabName][0];
        document.getElementById('panel-desc').innerText   = titles[tabName][1];
    }
    
    // Highlight sidebar active item
    document.querySelectorAll('.nav-item').forEach(item => {
        if (item.getAttribute('data-tab') === tabName) {
            item.classList.add('active');
        } else {
            item.classList.remove('active');
        }
    });

    // Toggle main visibility
    document.querySelectorAll('.dashboard-section').forEach(section => {
        if (section.id === `section-${tabName}`) {
            section.classList.add('active');
        } else {
            section.classList.remove('active');
        }
    });

    // Lazy load specific tab content
    if (tabName === 'dashboard' && !overviewData) {
        loadDashboardData();
    } else if (tabName === 'compare' && institutionsList.length === 0) {
        loadComparisonList();
    } else if (tabName === 'reports' && overviewData) {
        populateReportFilters();
    }
}

// ── Fetch & Bind Dashboard Home ──
async function loadDashboardData() {
    try {
        const response = await fetch('/api/overview');
        if (!response.ok) throw new Error('Overview fetch failed');
        overviewData = await response.json();
        currentFilters.year = overviewData.latest_year;

        // Bind key cards
        document.getElementById('stat-total-inst').innerText = overviewData.total_institutions;
        document.getElementById('stat-avg-score').innerText  = overviewData.avg_score;
        document.getElementById('stat-top-inst').innerText   = overviewData.top_institution;

        // Populate filter dropdowns
        populateDashboardFilters();

        // Load top 10 list table
        loadTopInstitutions();

        // Draw core overview charts
        drawScoreDistributionChart();
        drawHistoricalAverageChart();
        drawStateAnalysisChart();
    } catch (e) {
        console.error('Error loading dashboard statistics:', e);
    }
}

// ── Populate filter dropdowns from overview data ──
function populateDashboardFilters() {
    if (!overviewData) return;
    const yearSel  = document.getElementById('filter-year');
    const stateSel = document.getElementById('filter-state');
    yearSel.innerHTML = '';
    overviewData.years_covered.slice().reverse().forEach(yr => {
        const o = document.createElement('option');
        o.value = yr; o.innerText = yr;
        if (yr === overviewData.latest_year) o.selected = true;
        yearSel.appendChild(o);
    });
    overviewData.states.forEach(st => {
        const o = document.createElement('option');
        o.value = st; o.innerText = st;
        stateSel.appendChild(o);
    });
    document.getElementById('btn-apply-filters').addEventListener('click', () => {
        currentFilters.year      = parseInt(yearSel.value);
        currentFilters.state     = document.getElementById('filter-state').value;
        currentFilters.min_score = parseFloat(document.getElementById('filter-min-score').value) || 0;
        currentFilters.sort_by   = document.getElementById('filter-sort').value;
        currentFilters.order     = document.getElementById('filter-order').value;
        loadTopInstitutions();
        drawScoreDistributionChart();
        drawStateAnalysisChart();
    });
}

// ── Load Top Institutions Table (respects currentFilters) ──
async function loadTopInstitutions() {
    try {
        const f   = currentFilters;
        const url = `/api/top_institutions?year=${f.year || overviewData.latest_year}&n=10` +
                    `&state=${encodeURIComponent(f.state)}&min_score=${f.min_score}` +
                    `&sort_by=${f.sort_by}&order=${f.order}`;
        const res  = await fetch(url);
        const list = await res.json();
        const tbody = document.getElementById('top-inst-tbody');
        tbody.innerHTML = '';
        
        list.forEach(inst => {
            const tr = document.createElement('tr');
            tr.style.cursor = 'pointer';
            tr.innerHTML = `
                <td><strong>#${inst.Rank}</strong></td>
                <td>
                    <div style="font-weight: 600;">${inst['Institute Name']}</div>
                    <div style="font-size: 0.75rem; color: hsl(var(--muted-foreground));">${inst['Institute ID']} &bull; ${inst.City}, ${inst.State}</div>
                </td>
                <td style="text-align:center;">${inst.TLR}</td>
                <td style="text-align:center;">${inst.RPC}</td>
                <td style="text-align:center;">${inst.GO}</td>
                <td style="text-align:center;">${inst.OI}</td>
                <td style="text-align:center;">${inst.PERCEPTION}</td>
                <td><strong>${inst.Score}</strong></td>
                <td><span class="badge-pill ${inst.rec_color}">${inst.rec_badge} ${inst.recommendation}</span></td>
            `;
            tr.addEventListener('click', () => {
                // Pre-fill search with this ID, and transition to analytics
                const searchInput = document.getElementById('inst-search-input');
                searchInput.value = inst['Institute ID'];
                switchTab('analytics');
                fetchInstitutionDetails(inst['Institute ID']);
            });
            tbody.appendChild(tr);
        });
    } catch (e) {
        console.error('Error building top institutions board:', e);
    }
}

// ── Autocomplete Search Feature ──
function setupSearchAutocomplete() {
    const input = document.getElementById('inst-search-input');
    const suggestions = document.getElementById('search-suggestions');
    
    input.addEventListener('input', async () => {
        const q = input.value.trim();
        if (q.length < 2) {
            suggestions.style.display = 'none';
            return;
        }
        
        try {
            const res = await fetch(`/api/search?q=${encodeURIComponent(q)}`);
            const list = await res.json();
            
            if (list.length === 0) {
                suggestions.innerHTML = '<div class="suggestion-item"><div class="suggestion-name">No institution found</div></div>';
                suggestions.style.display = 'block';
                return;
            }
            
            suggestions.innerHTML = '';
            list.forEach(item => {
                const div = document.createElement('div');
                div.className = 'suggestion-item';
                div.innerHTML = `
                    <div class="suggestion-name">${item['Institute Name']}</div>
                    <div class="suggestion-meta">
                        <span>ID: ${item['Institute ID']}</span>
                        <span>${item.City}, ${item.State}</span>
                        <span>Score: ${item.Score || 'N/A'}</span>
                    </div>
                `;
                div.addEventListener('click', () => {
                    input.value = item['Institute Name'];
                    suggestions.style.display = 'none';
                    fetchInstitutionDetails(item['Institute ID']);
                });
                suggestions.appendChild(div);
            });
            suggestions.style.display = 'block';
        } catch (e) {
            console.error('Search error:', e);
        }
    });

    // Close when clicking outside
    document.addEventListener('click', (e) => {
        if (!input.contains(e.target) && !suggestions.contains(e.target)) {
            suggestions.style.display = 'none';
        }
    });
}

// ── Fetch & Display Detailed Analytics ──
async function fetchInstitutionDetails(id) {
    try {
        const res = await fetch(`/api/institution/${encodeURIComponent(id)}`);
        if (!res.ok) {
            alert('Institution detail fetch failed.');
            return;
        }
        const data = await res.json();
        
        // Show detail panel
        document.getElementById('analytics-initial-state').style.display = 'none';
        const profile = document.getElementById('analytics-profile-view');
        profile.style.display = 'flex';
        
        // Bind basics
        document.getElementById('detail-name').innerText = data.institute_name;
        document.getElementById('detail-id').innerText = data.institute_id;
        document.getElementById('detail-location').innerText = `${data.city}, ${data.state}`;
        document.getElementById('detail-years').innerText = data.years_in_ranking;
        
        // Dynamic YoY Indicator
        const growthEl = document.getElementById('detail-growth-rate');
        if (data.growth_rate > 0) {
            growthEl.className = 'kpi-val text-success';
            growthEl.innerHTML = `+${data.growth_rate}% <i class="bi bi-arrow-up-right" style="font-size:1.5rem; vertical-align:middle;"></i>`;
        } else if (data.growth_rate < 0) {
            growthEl.className = 'kpi-val text-danger';
            growthEl.innerHTML = `${data.growth_rate}% <i class="bi bi-arrow-down-right" style="font-size:1.5rem; vertical-align:middle;"></i>`;
        } else {
            growthEl.className = 'kpi-val';
            growthEl.innerHTML = `0%`;
        }

        document.getElementById('detail-score').innerText = data.nirf_score;
        document.getElementById('detail-rank').innerText = data.nirf_rank ? `#${data.nirf_rank}` : 'N/A';
        
        const recPill = document.getElementById('detail-rec');
        recPill.className = `badge-pill ${data.rec_color}`;
        recPill.innerHTML = `${data.rec_badge} ${data.recommendation}`;
        
        // Draw Radar Chart
        drawRadarChart(data.scores);

        // Draw Historical Trend Line Chart
        drawTrendChart(data.trend);

        // Build SWOT Audit Checkbox
        buildAuditChecks(data.improvement_areas, data.scores);
        
        // Setup PDF Executive report button listener
        document.getElementById('btn-print-report').onclick = () => {
            window.print();
        };

    } catch (e) {
        console.error('Error fetching details:', e);
    }
}

// ── Build AI SWOT Gap Checklist ──
function buildAuditChecks(improvementAreas, scores) {
    const container = document.getElementById('audit-improvement-checklist');
    container.innerHTML = '';
    
    if (improvementAreas.length === 0) {
        container.innerHTML = `
            <div class="badge-pill success" style="width:100%; display:flex; justify-content:center; padding: 1rem;">
                🟢 All qualitative metrics satisfy target standard (> 70.0). No significant regulatory gaps detected.
            </div>
        `;
        return;
    }
    
    // Advice generation lookup
    const adviceLookup = {
        'TLR': 'Deploy funds to recruit Ph.D. certified professors. Build additional smart classrooms and research labs.',
        'RPC': 'Establish specialized research centers. Issue financial incentives for faculty publishing in Scopus indexed journals.',
        'GO': 'Form active industry-academia partnerships. Organize job fairs, mock interviews, and career counseling.',
        'OI': 'Create scholarship opportunities for female, minority, and differently-abled students. Host national seminars.',
        'PERCEPTION': 'Launch public relations campaigns highlighting academic awards, faculty achievements, and placements.'
    };
    
    improvementAreas.forEach(area => {
        const div = document.createElement('div');
        div.className = 'gap-item';
        div.innerHTML = `
            <div style="display:flex; flex-direction:column; gap:0.25rem;">
                <div class="gap-metric">${area.label}</div>
                <div style="font-size: 0.8rem; color: hsl(var(--muted-foreground));">
                    <strong>AI Advice:</strong> ${adviceLookup[area.metric] || 'Optimize institutional metrics.'}
                </div>
            </div>
            <div style="text-align: right;">
                <div class="gap-tag">-${area.gap} Points Deficit</div>
                <div style="font-size: 0.75rem; color: hsl(var(--muted-foreground)); margin-top:0.25rem;">Current: ${area.score}</div>
            </div>
        `;
        container.appendChild(div);
    });
}

// ── AI Approval Predictor sliders logic ──
function setupPredictorSliders() {
    const sliders = ['TLR', 'RPC', 'GO', 'OI', 'PERCEPTION'];
    sliders.forEach(s => {
        const sliderEl = document.getElementById(`sim-${s}`);
        const valEl = document.getElementById(`sim-val-${s}`);
        
        sliderEl.addEventListener('input', () => {
            valEl.innerText = sliderEl.value;
            // Debounce predict fetch request
            clearTimeout(predictTimeout);
            predictTimeout = setTimeout(triggerAIPrediction, 250);
        });
    });
}

// ── Trigger Simulation Prediction ──
async function triggerAIPrediction() {
    const body = {
        TLR: parseFloat(document.getElementById('sim-TLR').value),
        RPC: parseFloat(document.getElementById('sim-RPC').value),
        GO: parseFloat(document.getElementById('sim-GO').value),
        OI: parseFloat(document.getElementById('sim-OI').value),
        PERCEPTION: parseFloat(document.getElementById('sim-PERCEPTION').value)
    };
    
    try {
        const res = await fetch('/api/predict', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(body)
        });
        const data = await res.json();
        
        // Update results
        document.getElementById('sim-pred-score').innerText = data.predicted_score;
        document.getElementById('sim-overall-score').innerText = data.overall_score;
        
        const pill = document.getElementById('sim-rec-badge');
        pill.className = `badge-pill ${data.rec_color}`;
        pill.innerHTML = `${data.rec_badge} ${data.recommendation}`;
        
        // Draw Feature Importance Chart
        drawFeatureImportanceChart(data.feature_importance);
    } catch (e) {
        console.error('Error simulating approval score:', e);
    }
}

// ── Document Checklist Setup ──
function setupDocumentChecklist() {
    const container = document.getElementById('checklist-container');
    container.innerHTML = '';
    
    REQUIRED_DOCS.forEach(doc => {
        const label = document.createElement('label');
        label.className = 'checklist-item';
        label.innerHTML = `
            <input type="checkbox" value="${doc}">
            <span class="checklist-label">${doc}</span>
        `;
        
        label.querySelector('input').addEventListener('change', updateDocumentComplianceMeter);
        container.appendChild(label);
    });

    // Mock Drag and drop setup
    const dropzone = document.getElementById('doc-dropzone');
    const mockFilePicker = document.getElementById('mock-file-picker');
    
    dropzone.addEventListener('click', () => {
        mockFilePicker.click();
    });

    mockFilePicker.addEventListener('change', (e) => {
        const files = Array.from(e.target.files);
        if (files.length === 0) return;
        
        let matchCount = 0;
        files.forEach(file => {
            const filename = file.name.toLowerCase();
            // Try to match keywords
            for (const [docName, keywords] of Object.entries(DOC_KEYWORDS)) {
                const matches = keywords.some(k => filename.includes(k));
                if (matches) {
                    // Find checklist checkbox and check it
                    const checkbox = container.querySelector(`input[value="${docName}"]`);
                    if (checkbox && !checkbox.checked) {
                        checkbox.checked = true;
                        matchCount++;
                    }
                    break;
                }
            }
        });
        
        if (matchCount > 0) {
            alert(`AI Document Reader matched & uploaded ${matchCount} file(s) successfully!`);
        } else {
            // Check a random unchecked document as fallback mockup
            const unchecked = Array.from(container.querySelectorAll('input:not(:checked)'));
            if (unchecked.length > 0) {
                const randomCheckbox = unchecked[Math.floor(Math.random() * unchecked.length)];
                randomCheckbox.checked = true;
                alert(`AI analyzed document '${files[0].name}' and verified it matches '${randomCheckbox.value}'.`);
            }
        }
        updateDocumentComplianceMeter();
        mockFilePicker.value = ''; // clear
    });

    updateDocumentComplianceMeter();
}

// ── Update Document Compliance circular meter ──
async function updateDocumentComplianceMeter() {
    const checkboxes = Array.from(document.querySelectorAll('#checklist-container input[type="checkbox"]'));
    const submitted = checkboxes.filter(cb => cb.checked).map(cb => cb.value);
    
    try {
        const res = await fetch('/api/document_check', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ submitted })
        });
        const data = await res.json();
        
        // Update circular gauge svg dashoffset
        const circle = document.getElementById('gauge-circle');
        const pct = data.sufficiency_percentage;
        const circumference = 2 * Math.PI * 50; // 314.159
        const offset = circumference - (pct / 100) * circumference;
        circle.style.strokeDashoffset = offset;
        
        // Labels
        document.getElementById('gauge-pct-text').innerText = `${pct}%`;
        
        const statusLabel = document.getElementById('compliance-status-lbl');
        statusLabel.innerText = data.status;
        statusLabel.className = `compliance-status-label text-${data.status_color}`;
        
        document.getElementById('compliance-feedback-text').innerText = data.recommendation;
        
        // List missing documents
        const missingList = document.getElementById('missing-docs-list');
        missingList.innerHTML = '';
        if (data.missing_documents.length === 0) {
            missingList.innerHTML = '<li style="color: hsl(var(--success)); list-style-type: none; font-weight:600;">🟢 No missing documents! Verification complete.</li>';
        } else {
            data.missing_documents.forEach(doc => {
                const li = document.createElement('li');
                li.style.color = 'hsl(var(--destructive))';
                li.style.fontSize = '0.85rem';
                li.style.fontWeight = '500';
                li.innerText = `⚠️ Missing: ${doc}`;
                missingList.appendChild(li);
            });
        }
    } catch (e) {
        console.error('Error updating compliance details:', e);
    }
}

// ── Reports Tab Setup ──
function setupReportsTab() {
    document.getElementById('btn-load-report').addEventListener('click', loadReport);
    document.getElementById('btn-export-excel').addEventListener('click', () => triggerExport('excel'));
    document.getElementById('btn-export-csv').addEventListener('click',   () => triggerExport('csv'));
    document.getElementById('btn-export-pdf').addEventListener('click',   () => triggerExport('pdf'));
}

function populateReportFilters() {
    if (!overviewData) return;
    const rptYear  = document.getElementById('rpt-year');
    const rptState = document.getElementById('rpt-state');
    if (rptYear.options.length > 0) return; // already populated
    overviewData.years_covered.slice().reverse().forEach(yr => {
        const o = document.createElement('option');
        o.value = yr; o.innerText = yr;
        if (yr === overviewData.latest_year) o.selected = true;
        rptYear.appendChild(o);
    });
    overviewData.states.forEach(st => {
        const o = document.createElement('option');
        o.value = st; o.innerText = st;
        rptState.appendChild(o);
    });
}

async function loadReport() {
    const year     = document.getElementById('rpt-year').value;
    const state    = document.getElementById('rpt-state').value;
    const minScore = document.getElementById('rpt-min-score').value || 0;
    const rec      = document.getElementById('rpt-rec').value;
    const url = `/api/batch_report?year=${year}&n=200&state=${encodeURIComponent(state)}` +
                `&min_score=${minScore}&recommendation=${encodeURIComponent(rec)}&sort_by=rank&order=asc`;
    try {
        const res  = await fetch(url);
        const data = await res.json();
        if (!Array.isArray(data)) { alert('No data returned.'); return; }

        // KPIs
        const avgScore = data.length ? (data.reduce((s, r) => s + r.nirf_score, 0) / data.length).toFixed(2) : 0;
        const strong   = data.filter(r => r.recommendation.includes('Strongly')).length;
        const improve  = data.filter(r => r.recommendation.includes('Conditional') || r.recommendation.includes('Not')).length;
        document.getElementById('rpt-total').innerText  = data.length;
        document.getElementById('rpt-avg').innerText    = avgScore;
        document.getElementById('rpt-strong').innerText = strong;
        document.getElementById('rpt-improve').innerText = improve;
        document.getElementById('rpt-kpi-row').style.display = '';

        // Table
        const tbody = document.getElementById('rpt-tbody');
        tbody.innerHTML = '';
        data.forEach(r => {
            const tr = document.createElement('tr');
            tr.innerHTML = `
                <td><strong>#${r.rank}</strong></td>
                <td><div style="font-weight:600;">${r.institute_name}</div>
                    <div style="font-size:0.75rem;color:hsl(var(--muted-foreground));">${r.institute_id}</div></td>
                <td>${r.city}, ${r.state}</td>
                <td><strong>${r.nirf_score}</strong></td>
                <td>${r.TLR ?? '-'}</td><td>${r.RPC ?? '-'}</td>
                <td>${r.GO ?? '-'}</td><td>${r.OI ?? '-'}</td><td>${r.PERCEPTION ?? '-'}</td>
                <td>${r.overall_score}</td>
                <td><span class="badge-pill ${r.rec_color}">${r.rec_badge} ${r.recommendation}</span></td>
            `;
            tbody.appendChild(tr);
        });
        document.getElementById('rpt-count-label').innerText = `${data.length} institutions`;
        document.getElementById('rpt-table-card').style.display = '';
    } catch (e) {
        console.error('Report load error:', e);
    }
}

function triggerExport(format) {
    const year     = document.getElementById('rpt-year').value || (overviewData && overviewData.latest_year) || '';
    const state    = document.getElementById('rpt-state').value;
    const minScore = document.getElementById('rpt-min-score').value || 0;
    const rec      = document.getElementById('rpt-rec').value;
    const url = `/api/export/${format}?year=${year}&state=${encodeURIComponent(state)}` +
                `&min_score=${minScore}&recommendation=${encodeURIComponent(rec)}`;
    if (format === 'pdf') {
        window.open(url, '_blank');
    } else {
        const a = document.createElement('a');
        a.href = url; a.download = ''; a.click();
    }
}
async function setupComparisonSelectors() {
    try {
        const res = await fetch('/api/institutions_list');
        institutionsList = await res.json();
        
        const sel1 = document.getElementById('comp-select-1');
        const sel2 = document.getElementById('comp-select-2');
        
        sel1.innerHTML = '<option value="">Select First Institution</option>';
        sel2.innerHTML = '<option value="">Select Second Institution</option>';
        
        institutionsList.forEach(item => {
            const opt1 = document.createElement('option');
            opt1.value = item['Institute ID'];
            opt1.innerText = item['Institute Name'];
            
            const opt2 = opt1.cloneNode(true);
            
            sel1.appendChild(opt1);
            sel2.appendChild(opt2);
        });

        sel1.addEventListener('change', triggerComparison);
        sel2.addEventListener('change', triggerComparison);
    } catch (e) {
        console.error('Error fetching compare options:', e);
    }
}

// ── Load Comparison Details & Draw charts ──
async function triggerComparison() {
    const id1 = document.getElementById('comp-select-1').value;
    const id2 = document.getElementById('comp-select-2').value;
    
    if (!id1 || !id2) {
        document.getElementById('compare-initial-state').style.display = 'flex';
        document.getElementById('compare-results-view').style.display = 'none';
        return;
    }
    
    try {
        const res = await fetch(`/api/compare?id1=${encodeURIComponent(id1)}&id2=${encodeURIComponent(id2)}`);
        const data = await res.json();
        
        document.getElementById('compare-initial-state').style.display = 'none';
        document.getElementById('compare-results-view').style.display = 'block';
        
        // Bind Headers
        document.getElementById('compare-name-1').innerText = data.inst1.institute_name;
        document.getElementById('compare-id-1').innerText = data.inst1.institute_id;
        
        document.getElementById('compare-name-2').innerText = data.inst2.institute_name;
        document.getElementById('compare-id-2').innerText = data.inst2.institute_id;
        
        // Build table comparison rows
        const tbody = document.getElementById('compare-matrix-tbody');
        tbody.innerHTML = '';
        
        const rows = [
            { key: 'Score', label: 'Overall score (Score)', format: v => v, winHigher: true },
            { key: 'Rank', label: 'NIRF Ranking (Lower = Better)', format: v => `#${v}`, winHigher: false },
            { key: 'TLR', label: 'Teaching, Learning & Resources (TLR)', format: v => v, winHigher: true },
            { key: 'RPC', label: 'Research & Professional Practice (RPC)', format: v => v, winHigher: true },
            { key: 'GO', label: 'Graduation Outcomes (GO)', format: v => v, winHigher: true },
            { key: 'OI', label: 'Outreach & Inclusivity (OI)', format: v => v, winHigher: true },
            { key: 'PERCEPTION', label: 'Peer Perception (PERCEPTION)', format: v => v, winHigher: true }
        ];

        rows.forEach(r => {
            const v1 = r.key === 'Score' ? data.inst1.nirf_score : (r.key === 'Rank' ? data.inst1.nirf_rank : data.inst1.scores[r.key]);
            const v2 = r.key === 'Score' ? data.inst2.nirf_score : (r.key === 'Rank' ? data.inst2.nirf_rank : data.inst2.scores[r.key]);
            
            let isWinner1 = false;
            let isWinner2 = false;
            
            if (v1 !== null && v2 !== null) {
                if (r.winHigher) {
                    if (v1 > v2) isWinner1 = true;
                    else if (v2 > v1) isWinner2 = true;
                } else {
                    if (v1 < v2) isWinner1 = true;
                    else if (v2 < v1) isWinner2 = true;
                }
            }

            const tr = document.createElement('tr');
            tr.innerHTML = `
                <td><strong>${r.label}</strong></td>
                <td style="text-align:center;"><span class="${isWinner1 ? 'compare-cell-val winner' : 'compare-cell-val'}">${r.format(v1)}</span></td>
                <td style="text-align:center;"><span class="${isWinner2 ? 'compare-cell-val winner' : 'compare-cell-val'}">${r.format(v2)}</span></td>
            `;
            tbody.appendChild(tr);
        });

        // AI Recommendation row
        const trRec = document.createElement('tr');
        trRec.innerHTML = `
            <td><strong>AI Approval Recommendation</strong></td>
            <td style="text-align:center;"><span class="badge-pill ${data.inst1.rec_color}">${data.inst1.recommendation}</span></td>
            <td style="text-align:center;"><span class="badge-pill ${data.inst2.rec_color}">${data.inst2.recommendation}</span></td>
        `;
        tbody.appendChild(trRec);

        // Draw Comparison Chart
        drawComparisonChart(data.inst1, data.inst2);

    } catch (e) {
        console.error('Error executing comparison:', e);
    }
}

// ── Chart.js Setup and Formatting Helpers ──
function getChartColors() {
    const isDark = document.documentElement.classList.contains('dark');
    return {
        text: isDark ? '#f3f4f6' : '#1f2937',
        grid: isDark ? 'rgba(255, 255, 255, 0.1)' : 'rgba(0, 0, 0, 0.05)',
        accent1: 'rgba(59, 130, 246, 0.85)',
        accent1Glow: 'rgba(59, 130, 246, 0.2)',
        accent2: 'rgba(168, 85, 247, 0.85)',
        accent2Glow: 'rgba(168, 85, 247, 0.2)',
        accent3: 'rgba(234, 179, 8, 0.85)',
        accent4: 'rgba(239, 68, 68, 0.85)'
    };
}

function recreateChartsForTheme() {
    // Redraw all visible charts to match theme grid lines/text colors
    if (activeTab === 'dashboard') {
        drawScoreDistributionChart();
        drawHistoricalAverageChart();
        drawStateAnalysisChart();
    } else if (activeTab === 'analytics') {
        const detailId = document.getElementById('detail-id').innerText;
        if (detailId) fetchInstitutionDetails(detailId);
    } else if (activeTab === 'predictor') {
        triggerAIPrediction();
    } else if (activeTab === 'compare') {
        triggerComparison();
    }
}

// 1. Dashboard: Score Distribution Histogram
async function drawScoreDistributionChart() {
    try {
        const year = currentFilters.year || (overviewData && overviewData.latest_year);
        const res = await fetch(`/api/score_distribution?year=${year}`);
        const data = await res.json();
        
        const colors = getChartColors();
        const ctx = document.getElementById('chart-score-dist').getContext('2d');
        
        if (activeCharts['scoreDist']) activeCharts['scoreDist'].destroy();
        
        activeCharts['scoreDist'] = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: data.labels,
                datasets: [{
                    label: 'Number of Institutions',
                    data: data.counts,
                    backgroundColor: colors.accent1,
                    borderRadius: 6
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: false },
                    tooltip: {
                        backgroundColor: 'rgba(0,0,0,0.85)',
                        titleFont: { family: 'Plus Jakarta Sans' },
                        bodyFont: { family: 'Plus Jakarta Sans' }
                    }
                },
                scales: {
                    x: {
                        ticks: { color: colors.text, font: { family: 'Plus Jakarta Sans' } },
                        grid: { color: colors.grid }
                    },
                    y: {
                        ticks: { color: colors.text, font: { family: 'Plus Jakarta Sans' } },
                        grid: { color: colors.grid }
                    }
                }
            }
        });
    } catch (e) {
        console.error('Error drawing Score Distribution chart:', e);
    }
}

// 2. Dashboard: Historical Averages (Min, Avg, Max)
async function drawHistoricalAverageChart() {
    try {
        const res = await fetch('/api/yearly_avg');
        const list = await res.json();
        
        const labels = list.map(item => item.year);
        const avgScores = list.map(item => item.avg_score);
        const maxScores = list.map(item => item.max_score);
        const minScores = list.map(item => item.min_score);
        
        const colors = getChartColors();
        const ctx = document.getElementById('chart-yearly-trend').getContext('2d');
        
        if (activeCharts['yearlyTrend']) activeCharts['yearlyTrend'].destroy();
        
        activeCharts['yearlyTrend'] = new Chart(ctx, {
            type: 'line',
            data: {
                labels: labels,
                datasets: [
                    {
                        label: 'Max NIRF Score',
                        data: maxScores,
                        borderColor: colors.accent2,
                        backgroundColor: 'transparent',
                        borderWidth: 2,
                        tension: 0.3,
                        pointRadius: 4
                    },
                    {
                        label: 'Average Score',
                        data: avgScores,
                        borderColor: colors.accent1,
                        backgroundColor: colors.accent1Glow,
                        borderWidth: 3,
                        fill: true,
                        tension: 0.3,
                        pointRadius: 5
                    },
                    {
                        label: 'Min NIRF Score',
                        data: minScores,
                        borderColor: colors.accent3,
                        backgroundColor: 'transparent',
                        borderWidth: 2,
                        tension: 0.3,
                        pointRadius: 4
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'top',
                        labels: { color: colors.text, font: { family: 'Plus Jakarta Sans', weight: '500' } }
                    },
                    tooltip: {
                        backgroundColor: 'rgba(0,0,0,0.85)',
                        titleFont: { family: 'Plus Jakarta Sans' },
                        bodyFont: { family: 'Plus Jakarta Sans' }
                    }
                },
                scales: {
                    x: {
                        ticks: { color: colors.text, font: { family: 'Plus Jakarta Sans' } },
                        grid: { color: colors.grid }
                    },
                    y: {
                        ticks: { color: colors.text, font: { family: 'Plus Jakarta Sans' } },
                        grid: { color: colors.grid }
                    }
                }
            }
        });
    } catch (e) {
        console.error('Error drawing Historical Average chart:', e);
    }
}

// 3. Dashboard: State analysis count/avg score
async function drawStateAnalysisChart() {
    try {
        const year = currentFilters.year || (overviewData && overviewData.latest_year);
        const res = await fetch(`/api/state_analysis?year=${year}`);
        const list = await res.json();
        
        const labels = list.map(item => item.State);
        const counts = list.map(item => item.count);
        const averages = list.map(item => item.avg_score);
        
        const colors = getChartColors();
        const ctx = document.getElementById('chart-state-analysis').getContext('2d');
        
        if (activeCharts['stateAnalysis']) activeCharts['stateAnalysis'].destroy();
        
        activeCharts['stateAnalysis'] = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: labels,
                datasets: [
                    {
                        label: 'Institutions Monitored',
                        data: counts,
                        backgroundColor: colors.accent1,
                        yAxisID: 'y'
                    },
                    {
                        label: 'Average Score',
                        data: averages,
                        borderColor: colors.accent2,
                        backgroundColor: 'transparent',
                        type: 'line',
                        borderWidth: 2,
                        yAxisID: 'y1',
                        tension: 0.3
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'top',
                        labels: { color: colors.text, font: { family: 'Plus Jakarta Sans', weight: '500' } }
                    }
                },
                scales: {
                    x: {
                        ticks: { color: colors.text, font: { family: 'Plus Jakarta Sans' } },
                        grid: { color: colors.grid }
                    },
                    y: {
                        ticks: { color: colors.text },
                        grid: { color: colors.grid },
                        title: { display: true, text: 'No. of Institutes', color: colors.text }
                    },
                    y1: {
                        position: 'right',
                        ticks: { color: colors.text },
                        grid: { drawOnChartArea: false }, // avoid grid overlapping
                        title: { display: true, text: 'Avg Score', color: colors.text }
                    }
                }
            }
        });
    } catch (e) {
        console.error('Error drawing State Analysis chart:', e);
    }
}

// 4. Analytics: Radar Chart of 5 core criteria
function drawRadarChart(scores) {
    const labels = [
        'Teaching, Learning & Resources',
        'Research & Professional Practice',
        'Graduation Outcomes',
        'Outreach & Inclusivity',
        'Peer Perception'
    ];
    const dataVals = [
        scores.TLR || 0,
        scores.RPC || 0,
        scores.GO || 0,
        scores.OI || 0,
        scores.PERCEPTION || 0
    ];
    
    const colors = getChartColors();
    const ctx = document.getElementById('chart-analytics-radar').getContext('2d');
    
    if (activeCharts['analyticsRadar']) activeCharts['analyticsRadar'].destroy();
    
    activeCharts['analyticsRadar'] = new Chart(ctx, {
        type: 'radar',
        data: {
            labels: labels,
            datasets: [{
                label: 'Score Profile',
                data: dataVals,
                backgroundColor: colors.accent1Glow,
                borderColor: colors.accent1,
                borderWidth: 3,
                pointBackgroundColor: colors.accent1,
                pointBorderColor: '#fff',
                pointHoverBackgroundColor: '#fff',
                pointHoverBorderColor: colors.accent1
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false }
            },
            scales: {
                r: {
                    angleLines: { color: colors.grid },
                    grid: { color: colors.grid },
                    pointLabels: {
                        color: colors.text,
                        font: { family: 'Plus Jakarta Sans', size: 10, weight: '600' }
                    },
                    ticks: {
                        backdropColor: 'transparent',
                        color: colors.text,
                        showLabelBackdrop: false,
                        font: { size: 9 }
                    },
                    min: 0,
                    max: 100
                }
            }
        }
    });
}

// 5. Analytics: YoY Trend Chart (dual-axis Line/Column)
function drawTrendChart(trendData) {
    const years = trendData.map(t => t.Year);
    const scores = trendData.map(t => t.Score);
    const ranks = trendData.map(t => t.Rank);
    
    const colors = getChartColors();
    const ctx = document.getElementById('chart-analytics-trend').getContext('2d');
    
    if (activeCharts['analyticsTrend']) activeCharts['analyticsTrend'].destroy();
    
    activeCharts['analyticsTrend'] = new Chart(ctx, {
        type: 'line',
        data: {
            labels: years,
            datasets: [
                {
                    label: 'Score Trajectory',
                    data: scores,
                    borderColor: colors.accent1,
                    backgroundColor: colors.accent1Glow,
                    borderWidth: 3,
                    yAxisID: 'y',
                    tension: 0.25,
                    fill: true,
                    pointRadius: 4
                },
                {
                    label: 'Ranking Trend',
                    data: ranks,
                    borderColor: colors.accent2,
                    backgroundColor: 'transparent',
                    borderWidth: 2,
                    borderDash: [5, 5],
                    yAxisID: 'y1',
                    tension: 0.25,
                    pointRadius: 4
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'top',
                    labels: { color: colors.text, font: { family: 'Plus Jakarta Sans', weight: '600' } }
                }
            },
            scales: {
                x: {
                    ticks: { color: colors.text, font: { family: 'Plus Jakarta Sans' } },
                    grid: { color: colors.grid }
                },
                y: {
                    ticks: { color: colors.text },
                    grid: { color: colors.grid },
                    title: { display: true, text: 'NIRF Score', color: colors.text }
                },
                y1: {
                    position: 'right',
                    ticks: { color: colors.text },
                    grid: { drawOnChartArea: false },
                    reverse: true, // Rank 1 at top
                    title: { display: true, text: 'NIRF Rank', color: colors.text }
                }
            }
        }
    });
}

// 6. Predictor: Feature Importance breakdown
function drawFeatureImportanceChart(importances) {
    const labels = Object.keys(importances);
    const values = Object.values(importances);
    
    const colors = getChartColors();
    const ctx = document.getElementById('chart-feature-importance').getContext('2d');
    
    if (activeCharts['importance']) activeCharts['importance'].destroy();
    
    activeCharts['importance'] = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [{
                label: 'AI Decision Importance (%)',
                data: values,
                backgroundColor: [
                    colors.accent1,
                    colors.accent2,
                    colors.accent3,
                    'rgba(239, 68, 68, 0.85)',
                    'rgba(16, 185, 129, 0.85)'
                ],
                borderRadius: 4
            }]
        },
        options: {
            indexAxis: 'y', // horizontal bar chart
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false }
            },
            scales: {
                x: {
                    ticks: { color: colors.text, font: { family: 'Plus Jakarta Sans' } },
                    grid: { color: colors.grid }
                },
                y: {
                    ticks: { color: colors.text, font: { family: 'Plus Jakarta Sans' } },
                    grid: { color: colors.grid }
                }
            }
        }
    });
}

// 7. Comparison: Side-by-side grouped bar chart
function drawComparisonChart(inst1, inst2) {
    const labels = [
        'TLR (Teaching)',
        'RPC (Research)',
        'GO (Graduation)',
        'OI (Outreach)',
        'Perception'
    ];
    
    const val1 = [
        inst1.scores.TLR || 0,
        inst1.scores.RPC || 0,
        inst1.scores.GO || 0,
        inst1.scores.OI || 0,
        inst1.scores.PERCEPTION || 0
    ];
    
    const val2 = [
        inst2.scores.TLR || 0,
        inst2.scores.RPC || 0,
        inst2.scores.GO || 0,
        inst2.scores.OI || 0,
        inst2.scores.PERCEPTION || 0
    ];
    
    const colors = getChartColors();
    const ctx = document.getElementById('chart-comparison-bar').getContext('2d');
    
    if (activeCharts['compareBar']) activeCharts['compareBar'].destroy();
    
    activeCharts['compareBar'] = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [
                {
                    label: inst1.institute_name,
                    data: val1,
                    backgroundColor: colors.accent1,
                    borderRadius: 4
                },
                {
                    label: inst2.institute_name,
                    data: val2,
                    backgroundColor: colors.accent2,
                    borderRadius: 4
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'top',
                    labels: { color: colors.text, font: { family: 'Plus Jakarta Sans', weight: '600' } }
                }
            },
            scales: {
                x: {
                    ticks: { color: colors.text, font: { family: 'Plus Jakarta Sans' } },
                    grid: { color: colors.grid }
                },
                y: {
                    ticks: { color: colors.text, font: { family: 'Plus Jakarta Sans' } },
                    grid: { color: colors.grid },
                    min: 0,
                    max: 100
                }
            }
        }
    });
}

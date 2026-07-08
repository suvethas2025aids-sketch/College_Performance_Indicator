import glob
import io
import os
from datetime import datetime

import numpy as np
import pandas as pd
from flask import Flask, jsonify, render_template, request, send_file
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import StandardScaler

app = Flask(__name__)

# ── Constants ─────────────────────────────────────────────────────────────────
NIRF_COLS  = ['Institute ID', 'Institute Name', 'TLR', 'RPC', 'GO', 'OI',
               'PERCEPTION', 'City', 'State', 'Score', 'Rank']
SCORE_COLS = ['TLR', 'RPC', 'GO', 'OI', 'PERCEPTION']
WEIGHTS    = {'TLR': 0.30, 'RPC': 0.20, 'GO': 0.20, 'OI': 0.15, 'PERCEPTION': 0.15}

SCORE_LABELS = {
    'TLR': 'Teaching, Learning & Resources',
    'RPC': 'Research & Professional Practice',
    'GO':  'Graduation Outcomes',
    'OI':  'Outreach & Inclusivity',
    'PERCEPTION': 'Peer Perception'
}

REQUIRED_DOCS = [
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
]

# ── Global state ──────────────────────────────────────────────────────────────
nirf_data              = {}
combined_df            = None
institutions_df        = None
documents_df           = None
approvals_df           = None
compliance_checklist_df = None
compliance_rules_df    = None
scaler                 = StandardScaler()
rf_model               = RandomForestRegressor(n_estimators=200, random_state=42)
model_trained          = False

# ── Data loading & ML ─────────────────────────────────────────────────────────
def load_data():
    global combined_df, model_trained, institutions_df, documents_df, approvals_df, compliance_checklist_df, compliance_rules_df
    folder  = os.path.dirname(os.path.abspath(__file__))
    files   = sorted(glob.glob(os.path.join(folder, 'NIRF*.csv')))
    frames  = []
    for fp in files:
        year = ''.join(filter(str.isdigit, os.path.basename(fp)))[-4:]
        try:
            df = pd.read_csv(fp, usecols=lambda c: c in NIRF_COLS)
            df['Year'] = int(year)
            df['Rank'] = pd.to_numeric(df['Rank'], errors='coerce')
            for c in SCORE_COLS:
                df[c] = pd.to_numeric(df[c], errors='coerce')
            df['Score'] = pd.to_numeric(df['Score'], errors='coerce')
            nirf_data[int(year)] = df
            frames.append(df)
        except Exception as e:
            print(f"Error loading {fp}: {e}")
    
    if frames:
        combined_df = pd.concat(frames, ignore_index=True)
        _train_model()
        print(f"Loaded {len(combined_df)} NIRF records across {len(nirf_data)} years.")

    # Load additional datasets (optional)
    for attr, fname in [('institutions_df', 'institutions_data.csv'),
                        ('documents_df', 'document_submissions.csv'),
                        ('approvals_df', 'approval_decisions.csv'),
                        ('compliance_checklist_df', 'compliance_checklist.csv'),
                        ('compliance_rules_df', 'compliance_rules.csv')]:
        try:
            globals()[attr] = pd.read_csv(os.path.join(folder, fname))
            print(f"Loaded {fname}")
        except Exception:
            pass

def _train_model():
    global model_trained
    df = combined_df.dropna(subset=SCORE_COLS + ['Score'])
    if len(df) < 20:
        return
    X = scaler.fit_transform(df[SCORE_COLS].values)
    y = df['Score'].values
    rf_model.fit(X, y)
    model_trained = True

# ── Helpers ───────────────────────────────────────────────────────────────────
def _recommendation(score):
    if score >= 85: return "Strongly Recommended for Approval"
    if score >= 70: return "Recommended for Approval"
    if score >= 60: return "Conditional Approval – Requires Improvement"
    return "Not Recommended – Significant Improvements Required"

def _rec_color(score):
    if score >= 85: return "success"
    if score >= 70: return "primary"
    if score >= 60: return "warning"
    return "danger"

def _rec_badge(score):
    if score >= 85: return "[A]"
    if score >= 70: return "[B]"
    if score >= 60: return "[C]"
    return "[D]"

def _overall(row):
    return round(sum(float(row[c]) * w for c, w in WEIGHTS.items()
                     if pd.notna(row[c])), 2)

def _improvement_areas(row):
    return [
        {'metric': c, 'label': SCORE_LABELS[c],
         'score': round(float(row[c]), 2),
         'gap': round(70 - float(row[c]), 2)}
        for c in SCORE_COLS if pd.notna(row[c]) and float(row[c]) < 70
    ]

def _latest_year():
    return sorted(nirf_data.keys())[-1]

# ── Routes ────────────────────────────────────────────────────────────────────
@app.route('/')
def index():
    return render_template('index.html')

# Overview stats
@app.route('/api/overview')
def api_overview():
    if combined_df is None:
        return jsonify({'error': 'Data not loaded'}), 500
    ly  = _latest_year()
    lat = nirf_data[ly]
    return jsonify({
        'total_institutions': int(combined_df['Institute ID'].nunique()),
        'years_covered': sorted(nirf_data.keys()),
        'latest_year': ly,
        'avg_score': round(float(lat['Score'].mean()), 2),
        'top_institution': lat.nsmallest(1, 'Rank').iloc[0]['Institute Name'],
        'total_records': len(combined_df),
        'states': sorted(lat['State'].dropna().unique().tolist()),
        'score_labels': SCORE_LABELS,
    })

# Top institutions  (filter: state, min_score, sort_by, order)
@app.route('/api/top_institutions')
def api_top():
    year      = int(request.args.get('year', _latest_year()))
    n         = int(request.args.get('n', 10))
    state     = request.args.get('state', '').strip()
    min_score = float(request.args.get('min_score', 0))
    sort_by   = request.args.get('sort_by', 'Rank')
    order     = request.args.get('order', 'asc')
    if year not in nirf_data:
        return jsonify({'error': 'Year not found'}), 404
    df = nirf_data[year][['Institute ID', 'Institute Name', 'Score', 'Rank', 'City', 'State'] + SCORE_COLS].copy()
    if state:
        df = df[df['State'].str.lower() == state.lower()]
    if min_score:
        df = df[df['Score'] >= min_score]
    valid_sort = ['Rank', 'Score', 'TLR', 'RPC', 'GO', 'OI', 'PERCEPTION']
    if sort_by not in valid_sort:
        sort_by = 'Rank'
    df = df.sort_values(sort_by, ascending=(order == 'asc')).head(n)
    df['Rank'] = df['Rank'].astype(int)
    records = df.to_dict('records')
    for r in records:
        r['overall_score'] = _overall(r)
        r['recommendation'] = _recommendation(r['overall_score'])
        r['rec_color']      = _rec_color(r['overall_score'])
        r['rec_badge']      = _rec_badge(r['overall_score'])
    return jsonify(records)

# Institution detail
@app.route('/api/institution/<path:inst_id>')
def api_institution(inst_id):
    if combined_df is None:
        return jsonify({'error': 'Data not loaded'}), 500
    rows = combined_df[combined_df['Institute ID'] == inst_id].sort_values('Year')
    if rows.empty:
        return jsonify({'error': 'Institution not found'}), 404
    latest  = rows.iloc[-1]
    scores  = {c: round(float(latest[c]), 2) for c in SCORE_COLS if pd.notna(latest[c])}
    overall = round(sum(scores[c] * WEIGHTS[c] for c in scores), 2)

    # Trend data
    trend = rows[['Year', 'Score', 'Rank']].copy()
    trend['Rank'] = trend['Rank'].fillna(0).astype(int)
    trend_list = trend.to_dict('records')

    # Year-over-year score change
    score_list = [r['Score'] for r in trend_list if r['Score']]
    growth = round(((score_list[-1] - score_list[0]) / score_list[0]) * 100, 2) if len(score_list) > 1 else 0

    return jsonify({
        'institute_id': inst_id,
        'institute_name': str(latest['Institute Name']),
        'city': str(latest.get('City', '')),
        'state': str(latest.get('State', '')),
        'latest_year': int(latest['Year']),
        'nirf_score': round(float(latest['Score']), 2),
        'nirf_rank': int(latest['Rank']) if not pd.isna(latest['Rank']) else None,
        'scores': scores,
        'score_labels': SCORE_LABELS,
        'overall_score': overall,
        'recommendation': _recommendation(overall),
        'rec_color': _rec_color(overall),
        'rec_badge': _rec_badge(overall),
        'improvement_areas': _improvement_areas(latest),
        'trend': trend_list,
        'growth_rate': growth,
        'years_in_ranking': len(rows),
    })

# Search
@app.route('/api/search')
def api_search():
    q    = request.args.get('q', '').strip().lower()
    year = int(request.args.get('year', _latest_year()))
    if not q or year not in nirf_data:
        return jsonify([])
    df   = nirf_data[year]
    mask = (df['Institute Name'].str.lower().str.contains(q, na=False) |
            df['Institute ID'].str.lower().str.contains(q, na=False) |
            df['State'].str.lower().str.contains(q, na=False) |
            df['City'].str.lower().str.contains(q, na=False))
    res  = df[mask][['Institute ID', 'Institute Name', 'Score', 'Rank', 'City', 'State']].head(20).copy()
    res['Rank'] = res['Rank'].astype('Int64')
    return jsonify(res.to_dict('records'))

# Score distribution
@app.route('/api/score_distribution')
def api_score_dist():
    year = int(request.args.get('year', _latest_year()))
    if year not in nirf_data:
        return jsonify({'error': 'Year not found'}), 404
    scores = nirf_data[year]['Score'].dropna().tolist()
    counts, edges = np.histogram(scores, bins=list(range(40, 105, 5)))
    labels = [f"{int(edges[i])}-{int(edges[i+1])}" for i in range(len(counts))]
    return jsonify({'labels': labels, 'counts': counts.tolist()})

# Yearly average trend
@app.route('/api/yearly_avg')
def api_yearly_avg():
    return jsonify([
        {'year': yr, 'avg_score': round(float(nirf_data[yr]['Score'].mean()), 2),
         'max_score': round(float(nirf_data[yr]['Score'].max()), 2),
         'min_score': round(float(nirf_data[yr]['Score'].min()), 2)}
        for yr in sorted(nirf_data.keys())
    ])

# State analysis  (filter: min_count, sort_by)
@app.route('/api/state_analysis')
def api_state():
    year      = int(request.args.get('year', _latest_year()))
    min_count = int(request.args.get('min_count', 0))
    sort_by   = request.args.get('sort_by', 'count')   # count | avg_score
    if year not in nirf_data:
        return jsonify({'error': 'Year not found'}), 404
    df = nirf_data[year].groupby('State').agg(
        count=('Institute ID', 'count'),
        avg_score=('Score', 'mean')
    ).reset_index()
    df['avg_score'] = df['avg_score'].round(2)
    if min_count:
        df = df[df['count'] >= min_count]
    sort_col = 'avg_score' if sort_by == 'avg_score' else 'count'
    return jsonify(df.sort_values(sort_col, ascending=False).head(15).to_dict('records'))

# Radar chart data for an institution
@app.route('/api/radar/<path:inst_id>')
def api_radar(inst_id):
    year = int(request.args.get('year', _latest_year()))
    if year not in nirf_data:
        return jsonify({'error': 'Year not found'}), 404
    row = nirf_data[year][nirf_data[year]['Institute ID'] == inst_id]
    if row.empty:
        return jsonify({'error': 'Not found'}), 404
    r = row.iloc[0]
    return jsonify({
        'labels': list(SCORE_LABELS.values()),
        'scores': [round(float(r[c]), 2) for c in SCORE_COLS],
        'keys': SCORE_COLS,
    })

# Compare two institutions
@app.route('/api/compare')
def api_compare():
    id1  = request.args.get('id1', '')
    id2  = request.args.get('id2', '')
    year = int(request.args.get('year', _latest_year()))
    if year not in nirf_data:
        return jsonify({'error': 'Year not found'}), 404
    df   = nirf_data[year]
    out  = []
    for iid in [id1, id2]:
        row = df[df['Institute ID'] == iid]
        if row.empty:
            out.append(None)
            continue
        r = row.iloc[0]
        scores  = {c: round(float(r[c]), 2) for c in SCORE_COLS}
        overall = round(sum(scores[c] * WEIGHTS[c] for c in scores), 2)
        out.append({
            'institute_id': iid,
            'institute_name': str(r['Institute Name']),
            'nirf_score': round(float(r['Score']), 2),
            'nirf_rank': int(r['Rank']) if not pd.isna(r['Rank']) else None,
            'scores': scores,
            'overall_score': overall,
            'recommendation': _recommendation(overall),
            'rec_color': _rec_color(overall),
        })
    return jsonify({'inst1': out[0], 'inst2': out[1], 'score_labels': SCORE_LABELS})

# AI Score predictor
@app.route('/api/predict', methods=['POST'])
def api_predict():
    if not model_trained:
        return jsonify({'error': 'Model not trained'}), 500
    data = request.get_json()
    try:
        vals = [float(data[c]) for c in SCORE_COLS]
    except (KeyError, ValueError) as e:
        return jsonify({'error': str(e)}), 400
    pred    = round(float(rf_model.predict(scaler.transform([vals]))[0]), 2)
    overall = round(sum(vals[i] * list(WEIGHTS.values())[i] for i in range(len(vals))), 2)
    # Feature importance
    importance = {c: round(float(rf_model.feature_importances_[i]) * 100, 1)
                  for i, c in enumerate(SCORE_COLS)}
    return jsonify({
        'predicted_score': pred,
        'overall_score': overall,
        'recommendation': _recommendation(pred),
        'rec_color': _rec_color(pred),
        'rec_badge': _rec_badge(pred),
        'feature_importance': importance,
    })

# Document sufficiency checker
@app.route('/api/document_check', methods=['POST'])
def api_doc_check():
    data      = request.get_json()
    submitted = set(data.get('submitted', []))
    required  = set(REQUIRED_DOCS)
    matching  = required & submitted
    missing   = required - submitted
    pct       = round(len(matching) / len(required) * 100, 1)
    return jsonify({
        'total_required': len(required),
        'submitted': len(submitted),
        'matching': len(matching),
        'sufficiency_percentage': pct,
        'missing_documents': sorted(missing),
        'status': 'Sufficient' if pct >= 80 else ('Partial' if pct >= 50 else 'Insufficient'),
        'status_color': 'success' if pct >= 80 else ('warning' if pct >= 50 else 'danger'),
        'recommendation': (
            'All critical documents submitted. Ready for review.' if pct >= 80
            else f'Please submit {len(missing)} missing document(s) before applying.'
        ),
    })

@app.route('/api/required_docs')
def api_required_docs():
    return jsonify(REQUIRED_DOCS)

# Batch report  (filter: state, category/compliance via rec, sort_by, order)
@app.route('/api/batch_report')
def api_batch():
    year       = int(request.args.get('year', _latest_year()))
    n          = int(request.args.get('n', 20))
    state      = request.args.get('state', '').strip()
    min_score  = float(request.args.get('min_score', 0))
    rec_filter = request.args.get('recommendation', '').strip().lower()
    sort_by    = request.args.get('sort_by', 'rank')
    order      = request.args.get('order', 'asc')
    if year not in nirf_data:
        return jsonify({'error': 'Year not found'}), 404
    df = nirf_data[year].copy()
    if state:
        df = df[df['State'].str.lower() == state.lower()]
    if min_score:
        df = df[df['Score'] >= min_score]
    results = []
    for _, row in df.iterrows():
        scores  = {c: round(float(row[c]), 2) for c in SCORE_COLS if pd.notna(row[c])}
        overall = round(sum(scores[c] * WEIGHTS[c] for c in scores), 2)
        rec     = _recommendation(overall)
        if rec_filter and rec_filter not in rec.lower():
            continue
        results.append({
            'institute_id': row['Institute ID'],
            'institute_name': row['Institute Name'],
            'rank': int(row['Rank']) if not pd.isna(row['Rank']) else 999,
            'nirf_score': round(float(row['Score']), 2),
            'overall_score': overall,
            'recommendation': rec,
            'rec_color': _rec_color(overall),
            'rec_badge': _rec_badge(overall),
            'city': row.get('City', ''),
            'state': row.get('State', ''),
        })
    sort_key  = 'nirf_score' if sort_by == 'score' else 'rank'
    results   = sorted(results, key=lambda x: x[sort_key], reverse=(order == 'desc'))
    return jsonify(results[:n])

# All institution IDs for a year (for dropdowns)  (filter: state)
@app.route('/api/institutions_list')
def api_inst_list():
    year  = int(request.args.get('year', _latest_year()))
    state = request.args.get('state', '').strip()
    if year not in nirf_data:
        return jsonify([])
    df = nirf_data[year][['Institute ID', 'Institute Name', 'State']].copy()
    if state:
        df = df[df['State'].str.lower() == state.lower()]
    df = df[['Institute ID', 'Institute Name']].sort_values('Institute Name')
    return jsonify(df.to_dict('records'))

# ── Export routes ─────────────────────────────────────────────────────────────

def _build_export_df(year, state='', min_score=0, rec_filter=''):
    """Build a filtered DataFrame for export."""
    df = nirf_data.get(year, pd.DataFrame()).copy()
    if state:
        df = df[df['State'].str.lower() == state.lower()]
    if min_score:
        df = df[df['Score'] >= min_score]
    rows = []
    for _, row in df.iterrows():
        scores  = {c: round(float(row[c]), 2) for c in SCORE_COLS if pd.notna(row[c])}
        overall = round(sum(scores[c] * WEIGHTS[c] for c in scores), 2)
        rec     = _recommendation(overall)
        if rec_filter and rec_filter not in rec.lower():
            continue
        rows.append({
            'Institute ID': row['Institute ID'],
            'Institute Name': row['Institute Name'],
            'City': row.get('City', ''),
            'State': row.get('State', ''),
            'Rank': int(row['Rank']) if not pd.isna(row['Rank']) else '',
            'NIRF Score': round(float(row['Score']), 2),
            'TLR': scores.get('TLR', ''),
            'RPC': scores.get('RPC', ''),
            'GO':  scores.get('GO', ''),
            'OI':  scores.get('OI', ''),
            'PERCEPTION': scores.get('PERCEPTION', ''),
            'Overall Score': overall,
            'Recommendation': rec,
            'Report Date': datetime.now().strftime('%Y-%m-%d'),
        })
    return pd.DataFrame(rows)

@app.route('/api/export/excel')
def export_excel():
    year       = int(request.args.get('year', _latest_year()))
    state      = request.args.get('state', '').strip()
    min_score  = float(request.args.get('min_score', 0))
    rec_filter = request.args.get('recommendation', '').strip().lower()
    if year not in nirf_data:
        return jsonify({'error': 'Year not found'}), 404
    df = _build_export_df(year, state, min_score, rec_filter)
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='NIRF Report')
        ws = writer.sheets['NIRF Report']
        # Auto-width columns
        for col in ws.columns:
            max_len = max(len(str(cell.value or '')) for cell in col)
            ws.column_dimensions[col[0].column_letter].width = min(max_len + 4, 50)
    buf.seek(0)
    fname = f'NIRF_Report_{year}_{datetime.now().strftime("%Y%m%d")}.xlsx'
    return send_file(buf, mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                     as_attachment=True, download_name=fname)

@app.route('/api/export/csv')
def export_csv():
    year       = int(request.args.get('year', _latest_year()))
    state      = request.args.get('state', '').strip()
    min_score  = float(request.args.get('min_score', 0))
    rec_filter = request.args.get('recommendation', '').strip().lower()
    if year not in nirf_data:
        return jsonify({'error': 'Year not found'}), 404
    df  = _build_export_df(year, state, min_score, rec_filter)
    buf = io.StringIO()
    df.to_csv(buf, index=False)
    buf.seek(0)
    fname = f'NIRF_Report_{year}_{datetime.now().strftime("%Y%m%d")}.csv'
    return send_file(io.BytesIO(buf.getvalue().encode()),
                     mimetype='text/csv', as_attachment=True, download_name=fname)

@app.route('/api/export/pdf')
def export_pdf():
    """Generate a styled HTML report and return it for browser print-to-PDF."""
    year       = int(request.args.get('year', _latest_year()))
    state      = request.args.get('state', '').strip()
    min_score  = float(request.args.get('min_score', 0))
    rec_filter = request.args.get('recommendation', '').strip().lower()
    if year not in nirf_data:
        return jsonify({'error': 'Year not found'}), 404
    df = _build_export_df(year, state, min_score, rec_filter)
    rows_html = ''
    for _, r in df.iterrows():
        color = {'Strongly Recommended for Approval': '#16a34a',
                 'Recommended for Approval': '#2563eb',
                 'Conditional Approval – Requires Improvement': '#d97706'}.get(r['Recommendation'], '#dc2626')
        rows_html += f"""<tr>
            <td>{r['Rank']}</td><td>{r['Institute Name']}</td>
            <td>{r['City']}, {r['State']}</td>
            <td>{r['NIRF Score']}</td><td>{r['TLR']}</td><td>{r['RPC']}</td>
            <td>{r['GO']}</td><td>{r['OI']}</td><td>{r['PERCEPTION']}</td>
            <td>{r['Overall Score']}</td>
            <td style="color:{color}; font-weight:600;">{r['Recommendation']}</td>
        </tr>"""
    filter_desc = ' | '.join(filter(None, [
        f'Year: {year}',
        f'State: {state}' if state else '',
        f'Min Score: {min_score}' if min_score else '',
        f'Filter: {rec_filter}' if rec_filter else '',
    ]))
    html = f"""<!DOCTYPE html><html><head><meta charset="UTF-8">
    <title>NIRF Performance Report {year}</title>
    <style>
        body{{font-family:Arial,sans-serif;font-size:11px;color:#111;margin:20px}}
        h1{{font-size:18px;color:#1e3a8a;margin-bottom:4px}}
        p.meta{{font-size:10px;color:#555;margin-bottom:16px}}
        table{{width:100%;border-collapse:collapse}}
        th{{background:#1e3a8a;color:white;padding:6px 8px;text-align:left;font-size:10px}}
        td{{padding:5px 8px;border-bottom:1px solid #e5e7eb;font-size:10px}}
        tr:nth-child(even){{background:#f8fafc}}
        @media print{{body{{margin:0}}}}
    </style></head><body>
    <h1>NIRF Institutional Performance Report - {year}</h1>
    <p class="meta">Generated: {datetime.now().strftime('%d %b %Y %H:%M')} | {filter_desc} | Total: {len(df)} institutions</p>
    <table><thead><tr>
        <th>Rank</th><th>Institution</th><th>Location</th><th>Score</th>
        <th>TLR</th><th>RPC</th><th>GO</th><th>OI</th><th>Perception</th>
        <th>Overall</th><th>Recommendation</th>
    </tr></thead><tbody>{rows_html}</tbody></table>
    <script>window.onload=()=>window.print();</script>
    </body></html>"""
    return html, 200, {'Content-Type': 'text/html; charset=utf-8'}

# ── NEW ENDPOINTS: Institution Details ────────────────────────────────────────

@app.route('/api/institution_profile/<path:inst_id>')
def api_institution_profile(inst_id):
    """Get detailed institutional profile from institutions_data.csv"""
    if institutions_df is None or institutions_df.empty:
        return jsonify({'error': 'Institution data not loaded'}), 500
    
    inst = institutions_df[institutions_df['Institute_ID'] == inst_id]
    if inst.empty:
        return jsonify({'error': 'Institution not found'}), 404
    
    row = inst.iloc[0]
    return jsonify({
        'institute_id': row['Institute_ID'],
        'institute_name': row['Institute_Name'],
        'city': row['City'],
        'state': row['State'],
        'category': row['Category'],
        'established_year': int(row['Established_Year']),
        'faculty_count': int(row['Faculty_Count']),
        'phd_faculty': int(row['PhD_Faculty']),
        'phd_percentage': round((int(row['PhD_Faculty']) / int(row['Faculty_Count']) * 100), 2) if int(row['Faculty_Count']) > 0 else 0,
        'student_count': int(row['Student_Count']),
        'lab_facilities': int(row['Lab_Facilities_Count']),
        'library_books': int(row['Library_Books']),
        'hostel_capacity': int(row['Hostel_Capacity']),
        'placements_percentage': round(row['Placements_%'], 2),
        'higher_ed_percentage': round(row['Higher_Ed_%'], 2),
        'publications': int(row['Publications']),
        'patents': int(row['Patents'])
    })

@app.route('/api/document_status/<path:inst_id>')
def api_document_status(inst_id):
    """Get document submission status for an institution"""
    if documents_df is None or documents_df.empty:
        return jsonify({'error': 'Document data not loaded'}), 500
    
    docs = documents_df[documents_df['Institute_ID'] == inst_id]
    if docs.empty:
        return jsonify({'error': 'No document records found'}), 404
    
    status_summary = docs['Verification_Status'].value_counts().to_dict()
    submitted_count = len(docs)
    
    docs_by_status = []
    for _, row in docs.iterrows():
        docs_by_status.append({
            'document_name': row['Document_Name'],
            'submission_date': row['Submission_Date'],
            'verification_status': row['Verification_Status'],
            'verification_date': row.get('Verification_Date', ''),
            'remarks': row.get('Remarks', '')
        })
    
    return jsonify({
        'institute_id': inst_id,
        'total_documents_submitted': submitted_count,
        'total_required_documents': 15,
        'status_summary': status_summary,
        'documents': docs_by_status,
        'compliance_percentage': round((submitted_count / 15) * 100, 2)
    })

@app.route('/api/compliance_status/<path:inst_id>')
def api_compliance_status(inst_id):
    """Get compliance checklist status for an institution"""
    if compliance_checklist_df is None or compliance_checklist_df.empty:
        return jsonify({'error': 'Compliance checklist data not loaded'}), 500
    
    compliance = compliance_checklist_df[compliance_checklist_df['Institute_ID'] == inst_id]
    if compliance.empty:
        return jsonify({'error': 'No compliance records found'}), 404
    
    row = compliance.iloc[0]
    return jsonify({
        'institute_id': inst_id,
        'total_required_documents': int(row['Total_Required_Documents']),
        'documents_completed': int(row['Documents_Completed']),
        'documents_pending': int(row['Documents_Pending']),
        'completion_percentage': round(row['Completion_%'], 2),
        'status': row['Status'],
        'last_updated': row['Last_Updated']
    })

@app.route('/api/approval_history/<path:inst_id>')
def api_approval_history(inst_id):
    """Get approval decision history for an institution"""
    if approvals_df is None or approvals_df.empty:
        return jsonify({'error': 'Approval data not loaded'}), 500
    
    approvals = approvals_df[approvals_df['Institute_ID'] == inst_id]
    if approvals.empty:
        return jsonify({'error': 'No approval records found'}), 404
    
    row = approvals.iloc[0]
    return jsonify({
        'institute_id': inst_id,
        'decision_date': row['Decision_Date'],
        'nirf_score': float(row['NIRF_Score']),
        'document_compliance_percentage': float(row['Document_Compliance_%']),
        'approval_score': float(row['Approval_Score']),
        'decision': row['Decision'],
        'recommendation': row['Recommendation'],
        'reviewer_comments': row.get('Reviewer_Comments', ''),
        'appeal_status': row.get('Appeal_Status', 'None')
    })

@app.route('/api/compliance_rules')
def api_compliance_rules():
    """Get all compliance rules"""
    if compliance_rules_df is None or compliance_rules_df.empty:
        return jsonify({'error': 'Compliance rules data not loaded'}), 500
    
    return jsonify(compliance_rules_df.to_dict('records'))

@app.route('/api/compliance_rules/<path:category>')
def api_compliance_rules_by_category(category):
    """Get compliance rules for a specific category"""
    if compliance_rules_df is None or compliance_rules_df.empty:
        return jsonify({'error': 'Compliance rules data not loaded'}), 500
    
    rules = compliance_rules_df[compliance_rules_df['Category'] == category]
    if rules.empty:
        return jsonify({'error': 'No rules found for this category'}), 404
    
    return jsonify(rules.to_dict('records'))

@app.route('/api/institutions_dashboard')
def api_institutions_dashboard():
    """Get dashboard overview of all institutions"""
    if institutions_df is None or institutions_df.empty:
        return jsonify({'error': 'Institution data not loaded'}), 500
    
    return jsonify({
        'total_institutions': len(institutions_df),
        'by_category': institutions_df['Category'].value_counts().to_dict(),
        'by_state': institutions_df['State'].value_counts().head(10).to_dict(),
        'avg_faculty': round(institutions_df['Faculty_Count'].mean(), 2),
        'avg_phd_percentage': round((institutions_df['PhD_Faculty'].sum() / institutions_df['Faculty_Count'].sum() * 100), 2),
        'avg_placements': round(institutions_df['Placements_%'].mean(), 2),
        'total_publications': int(institutions_df['Publications'].sum()),
        'total_patents': int(institutions_df['Patents'].sum())
    })

@app.route('/api/institutions_by_state/<path:state>')
def api_institutions_by_state(state):
    """Get all institutions in a specific state"""
    if institutions_df is None or institutions_df.empty:
        return jsonify({'error': 'Institution data not loaded'}), 500
    
    insts = institutions_df[institutions_df['State'] == state]
    if insts.empty:
        return jsonify({'error': f'No institutions found in {state}'}), 404
    
    return jsonify(insts[['Institute_ID', 'Institute_Name', 'City', 'Category', 'Faculty_Count', 'Placements_%']].to_dict('records'))

@app.route('/api/compliance_all_institutions')
def api_compliance_all():
    """Get compliance status for all institutions"""
    if compliance_checklist_df is None or compliance_checklist_df.empty:
        return jsonify({'error': 'Compliance data not loaded'}), 500
    
    df = compliance_checklist_df.sort_values('Completion_%', ascending=False)
    return jsonify(df.to_dict('records'))

# ── Boot ──────────────────────────────────────────────────────────────────────
load_data()

if __name__ == '__main__':
    app.run(debug=True, port=5000)

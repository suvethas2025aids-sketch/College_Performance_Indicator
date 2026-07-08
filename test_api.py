"""
Test Script for EduAI Rank & Compliance Tracker API Endpoints
Tests all API endpoints with filtering, sorting, and export functionality
Run: python test_api.py (server must be running on localhost:5000)
"""

import requests
import json
from datetime import datetime

BASE_URL = "http://127.0.0.1:5000"
RESULTS = []

def log_test(name, status, details=""):
    """Log test result"""
    symbol = "✅" if status else "❌"
    RESULTS.append((name, status, details))
    print(f"{symbol} {name}")
    if details:
        print(f"   └─ {details}")

def test_endpoint(method, endpoint, params=None, json_data=None, description=""):
    """Test an endpoint and return the response"""
    try:
        url = f"{BASE_URL}{endpoint}"
        if method == "GET":
            response = requests.get(url, params=params, timeout=5)
        elif method == "POST":
            response = requests.post(url, json=json_data, timeout=5)
        
        if response.status_code in [200, 201]:
            log_test(description or endpoint, True, f"Status: {response.status_code}")
            return response
        else:
            log_test(description or endpoint, False, f"Status: {response.status_code}, {response.text[:100]}")
            return None
    except Exception as e:
        log_test(description or endpoint, False, str(e)[:100])
        return None

print("\n" + "="*80)
print("🧪 EduAI API Test Suite - Testing All Endpoints")
print("="*80 + "\n")

# ── 1. BASIC OVERVIEW & STATS ──────────────────────────────────────────────
print("📊 [1] OVERVIEW & STATISTICS")
print("-" * 80)
resp = test_endpoint("GET", "/api/overview", description="Overview Dashboard")
if resp:
    data = resp.json()
    print(f"   Total Institutions: {data.get('total_institutions')}")
    print(f"   Years Covered: {data.get('years_covered')}")
    print(f"   Average Score: {data.get('avg_score')}")


# ── 2. NIRF RANKINGS WITH FILTERING & SORTING ──────────────────────────────
print("\n📈 [2] NIRF RANKINGS (Filtering & Sorting)")
print("-" * 80)

# Test 1: Top institutions (default)
resp = test_endpoint("GET", "/api/top_institutions", {"year": 2025, "n": 5}, 
                     description="Top 5 Institutions (2025)")
if resp:
    data = resp.json()
    print(f"   Records returned: {len(data)}")

# Test 2: Filter by state
resp = test_endpoint("GET", "/api/top_institutions", 
                     {"year": 2025, "state": "Delhi", "n": 5},
                     description="Top 5 in Delhi (2025)")

# Test 3: Filter by min score
resp = test_endpoint("GET", "/api/top_institutions",
                     {"year": 2025, "min_score": 70, "n": 10},
                     description="Top 10 with score >= 70")

# Test 4: Sort by different metric
resp = test_endpoint("GET", "/api/top_institutions",
                     {"year": 2025, "sort_by": "TLR", "order": "desc", "n": 5},
                     description="Top 5 sorted by TLR (Teaching)")

# ── 3. SEARCH ──────────────────────────────────────────────────────────────
print("\n🔍 [3] SEARCH FUNCTIONALITY")
print("-" * 80)
resp = test_endpoint("GET", "/api/search",
                     {"q": "IIT", "year": 2025},
                     description="Search for 'IIT' institutions")
if resp:
    data = resp.json()
    print(f"   Search results: {len(data)} found")

# ── 4. INSTITUTION DETAILS ─────────────────────────────────────────────────
print("\n🏢 [4] INSTITUTION PROFILE & DETAILS")
print("-" * 80)

# Get first institution ID from list
resp = test_endpoint("GET", "/api/institutions_list", {"year": 2025},
                     description="Fetch institution list")
if resp:
    insts = resp.json()
    if insts:
        inst_id = insts[0]['Institute ID']
        
        # Test institution detail
        resp = test_endpoint("GET", f"/api/institution/{inst_id}",
                            description=f"Institution Details: {inst_id}")
        if resp:
            data = resp.json()
            print(f"   Name: {data.get('institute_name')}")
            print(f"   City: {data.get('city')}, {data.get('state')}")
            print(f"   Latest NIRF Score: {data.get('nirf_score')}")
            print(f"   Recommendation: {data.get('recommendation')}")
        
        # Test institution profile from institutions_data.csv
        resp = test_endpoint("GET", f"/api/institution_profile/{inst_id}",
                            description=f"Institution Profile: {inst_id}")
        if resp:
            data = resp.json()
            print(f"   Faculty: {data.get('faculty_count')} (PhD: {data.get('phd_percentage')}%)")
            print(f"   Placements: {data.get('placements_percentage')}%")
            print(f"   Publications: {data.get('publications')}, Patents: {data.get('patents')}")
        
        # Test radar chart data
        resp = test_endpoint("GET", f"/api/radar/{inst_id}",
                            description="Radar Chart Data (Score breakdown)")
        
        # Test document status
        resp = test_endpoint("GET", f"/api/document_status/{inst_id}",
                            description="Document Submission Status")
        if resp:
            data = resp.json()
            print(f"   Documents Submitted: {data.get('total_documents_submitted')}/15")
            print(f"   Compliance: {data.get('compliance_percentage')}%")
        
        # Test compliance status
        resp = test_endpoint("GET", f"/api/compliance_status/{inst_id}",
                            description="Compliance Checklist Status")
        if resp:
            data = resp.json()
            print(f"   Completion: {data.get('completion_percentage')}%")
            print(f"   Status: {data.get('status')}")
        
        # Test approval history
        resp = test_endpoint("GET", f"/api/approval_history/{inst_id}",
                            description="Approval Decision History")
        if resp:
            data = resp.json()
            print(f"   Decision: {data.get('decision')}")
            print(f"   Approval Score: {data.get('approval_score')}")

# ── 5. COMPARATIVE ANALYSIS ────────────────────────────────────────────────
print("\n⚖️  [5] COMPARATIVE & ANALYTICAL ENDPOINTS")
print("-" * 80)

# State analysis
resp = test_endpoint("GET", "/api/state_analysis",
                     {"year": 2025, "sort_by": "count"},
                     description="State Analysis (by count)")
if resp:
    data = resp.json()
    print(f"   States analyzed: {len(data)}")

resp = test_endpoint("GET", "/api/state_analysis",
                     {"year": 2025, "sort_by": "avg_score"},
                     description="State Analysis (by average score)")

# Score distribution
resp = test_endpoint("GET", "/api/score_distribution",
                     {"year": 2025},
                     description="Score Distribution Histogram")

# Yearly trends
resp = test_endpoint("GET", "/api/yearly_avg",
                     description="Yearly Average Trend (2016-2025)")
if resp:
    data = resp.json()
    print(f"   Data points: {len(data)} years")

# ── 6. BATCH REPORTS WITH FILTERING ────────────────────────────────────────
print("\n📋 [6] BATCH REPORTS (Filtering & Sorting)")
print("-" * 80)

# Batch report - default
resp = test_endpoint("GET", "/api/batch_report",
                     {"year": 2025, "n": 10},
                     description="Batch Report - Top 10 (2025)")

# Batch report - filter by state
resp = test_endpoint("GET", "/api/batch_report",
                     {"year": 2025, "state": "Delhi", "n": 10},
                     description="Batch Report - Delhi institutions")

# Batch report - filter by recommendation
resp = test_endpoint("GET", "/api/batch_report",
                     {"year": 2025, "recommendation": "strongly", "n": 10},
                     description="Batch Report - Strongly Recommended institutions")

# Batch report - sort by score
resp = test_endpoint("GET", "/api/batch_report",
                     {"year": 2025, "sort_by": "score", "order": "desc", "n": 10},
                     description="Batch Report - Sorted by Score (descending)")

# ── 7. COMPLIANCE & RULES ──────────────────────────────────────────────────
print("\n✅ [7] COMPLIANCE & RULES MANAGEMENT")
print("-" * 80)

# All compliance rules
resp = test_endpoint("GET", "/api/compliance_rules",
                     description="All Compliance Rules")
if resp:
    data = resp.json()
    print(f"   Total rules: {len(data)}")

# Rules by category
resp = test_endpoint("GET", "/api/compliance_rules/University",
                     description="Compliance Rules for 'University' category")

# All compliance status
resp = test_endpoint("GET", "/api/compliance_all_institutions",
                     description="All Institutions Compliance Summary")
if resp:
    data = resp.json()
    print(f"   Institutions tracked: {len(data)}")

# ── 8. INSTITUTIONS DASHBOARD ──────────────────────────────────────────────
print("\n🎯 [8] INSTITUTIONS ANALYTICS DASHBOARD")
print("-" * 80)

resp = test_endpoint("GET", "/api/institutions_dashboard",
                     description="Institutions Dashboard Overview")
if resp:
    data = resp.json()
    print(f"   Total Institutions: {data.get('total_institutions')}")
    print(f"   Categories: {list(data.get('by_category', {}).keys())}")
    print(f"   Avg Faculty: {data.get('avg_faculty')}")
    print(f"   Avg Placements: {data.get('avg_placements')}%")

# Institutions by state
resp = test_endpoint("GET", "/api/institutions_by_state/Delhi",
                     description="Institutions in Delhi state")
if resp:
    data = resp.json()
    print(f"   Institutions found: {len(data)}")

# ── 9. AI SCORE PREDICTION ─────────────────────────────────────────────────
print("\n🤖 [9] AI SCORE PREDICTION")
print("-" * 80)

test_scores = {
    "TLR": 75.5,
    "RPC": 68.2,
    "GO": 82.1,
    "OI": 70.0,
    "PERCEPTION": 65.3
}

resp = test_endpoint("POST", "/api/predict",
                     json_data=test_scores,
                     description="AI Score Prediction with Feature Importance")
if resp:
    data = resp.json()
    print(f"   Predicted Score: {data.get('predicted_score')}")
    print(f"   Overall Score: {data.get('overall_score')}")
    print(f"   Recommendation: {data.get('recommendation')}")
    importance = data.get('feature_importance', {})
    print(f"   Top Factor: {max(importance, key=importance.get) if importance else 'N/A'}")

# ── 10. DOCUMENT COMPLIANCE CHECKER ────────────────────────────────────────
print("\n📄 [10] DOCUMENT COMPLIANCE CHECKER")
print("-" * 80)

docs = [
    "Affiliation Certificate",
    "Land Documents",
    "Building Completion Certificate",
    "Faculty Appointment Letters",
    "Lab Equipment List",
]

resp = test_endpoint("POST", "/api/document_check",
                     json_data={"submitted": docs},
                     description="Document Sufficiency Check (5/15 submitted)")
if resp:
    data = resp.json()
    print(f"   Submitted: {data.get('submitted')}/{data.get('total_required')}")
    print(f"   Sufficiency: {data.get('sufficiency_percentage')}%")
    print(f"   Status: {data.get('status')}")

# ── 11. EXPORTS (CSV, EXCEL, PDF) ──────────────────────────────────────────
print("\n💾 [11] EXPORT FUNCTIONALITY")
print("-" * 80)

# Test CSV export
resp = test_endpoint("GET", "/api/export/csv",
                     {"year": 2025, "n": 20},
                     description="Export to CSV")
if resp:
    print(f"   File size: {len(resp.content)} bytes")

# Test Excel export
resp = test_endpoint("GET", "/api/export/excel",
                     {"year": 2025, "n": 20},
                     description="Export to Excel (.xlsx)")
if resp:
    print(f"   File size: {len(resp.content)} bytes")

# Test PDF export (HTML with print styling)
resp = test_endpoint("GET", "/api/export/pdf",
                     {"year": 2025, "state": "Delhi"},
                     description="Export to PDF (browser print)")
if resp:
    print(f"   HTML content size: {len(resp.content)} bytes")

# ── 12. COMPARE INSTITUTIONS ──────────────────────────────────────────────
print("\n🔄 [12] COMPARATIVE ANALYSIS")
print("-" * 80)

resp = test_endpoint("GET", "/api/institutions_list", {"year": 2025},
                     description="Fetching institutions for comparison")
if resp:
    insts = resp.json()
    if len(insts) >= 2:
        id1, id2 = insts[0]['Institute ID'], insts[1]['Institute ID']
        resp = test_endpoint("GET", "/api/compare",
                            {"id1": id1, "id2": id2, "year": 2025},
                            description=f"Compare {insts[0]['Institute Name']} vs {insts[1]['Institute Name']}")

# ──────────────────────────────────────────────────────────────────────────
print("\n" + "="*80)
print("📊 TEST SUMMARY")
print("="*80)

passed = sum(1 for _, status, _ in RESULTS if status)
total = len(RESULTS)
percentage = (passed / total * 100) if total > 0 else 0

print(f"\n✅ Passed: {passed}/{total} ({percentage:.1f}%)")
print(f"\nTimestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

if passed == total:
    print("\n🎉 All tests passed! API is fully functional.")
else:
    print(f"\n⚠️  {total - passed} test(s) failed. Review logs above.")

print("\n" + "="*80 + "\n")


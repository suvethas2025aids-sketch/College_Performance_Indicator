# 🚀 EduAI Tracker - QUICK START GUIDE

## ⚡ Get Started in 60 Seconds

### **Step 1: Start the Server**
```bash
cd "d:\COE PROJECT"
python app.py
```
✅ Opens on: `http://127.0.0.1:5000/`

### **Step 2: Test Endpoints (Optional)**
```bash
# In another terminal
python test_api.py
```
✅ Runs 33 comprehensive API tests

### **Step 3: Access Dashboard**
```
http://127.0.0.1:5000/
```

---

## 📋 COMMON API CALLS (Copy & Paste)

### **1. Get Top 10 Institutions**
```
http://127.0.0.1:5000/api/top_institutions?year=2025&n=10
```

### **2. Get Top 5 in Delhi**
```
http://127.0.0.1:5000/api/top_institutions?year=2025&state=Delhi&n=5
```

### **3. Search for IIT**
```
http://127.0.0.1:5000/api/search?q=IIT&year=2025
```

### **4. Get Specific Institution Details**
```
http://127.0.0.1:5000/api/institution/IR-O-U-0435
```

### **5. State Analysis (Ranked by Score)**
```
http://127.0.0.1:5000/api/state_analysis?year=2025&sort_by=avg_score
```

### **6. Compare Two Institutions**
```
http://127.0.0.1:5000/api/compare?id1=IR-O-U-0435&id2=IR-O-U-0220&year=2025
```

### **7. Export to Excel** ⭐
```
http://127.0.0.1:5000/api/export/excel?year=2025&n=50
```

### **8. Export to CSV**
```
http://127.0.0.1:5000/api/export/csv?year=2025&state=Delhi
```

### **9. AI Score Prediction**
Use Postman or curl:
```bash
curl -X POST http://127.0.0.1:5000/api/predict \
  -H "Content-Type: application/json" \
  -d '{"TLR":75,"RPC":70,"GO":80,"OI":65,"PERCEPTION":75}'
```

### **10. Check Document Compliance**
```bash
curl -X POST http://127.0.0.1:5000/api/document_check \
  -H "Content-Type: application/json" \
  -d '{"submitted":["Affiliation Certificate","Land Documents","Building Completion Certificate"]}'
```

---

## 🔍 QUERY PARAMETERS CHEAT SHEET

| Parameter | Values | Example |
|-----------|--------|---------|
| `year` | 2016-2025 | `?year=2025` |
| `n` | 1-100 | `?n=20` |
| `state` | Any Indian state | `?state=Delhi` |
| `min_score` | 0-100 | `?min_score=70` |
| `sort_by` | Rank, Score, TLR, RPC, GO, OI, PERCEPTION | `?sort_by=Score` |
| `order` | asc, desc | `?order=desc` |
| `recommendation` | "strongly", "recommended", "conditional", "not" | `?recommendation=strongly` |
| `q` | Search keyword | `?q=IIT` |

---

## 📊 DATASETS LOADED

```
✅ NIRF Rankings: 1,000 records (2016-2025)
✅ Institution Profiles: 100 institutions
✅ Document Submissions: 1,500 records
✅ Approval Decisions: 100 records
✅ Compliance Checklist: 100 records
✅ Compliance Rules: 5 UGC/AICTE rules
```

---

## 💾 FILES & STRUCTURE

```
d:\COE PROJECT\
├── app.py                          # Main Flask application (1200+ lines)
├── test_api.py                     # Comprehensive API test suite
├── generate_sample_data.py         # Generate sample datasets
├── IMPLEMENTATION_GUIDE.md         # Full documentation
├── QUICKSTART.md                   # This file
│
├── templates/
│   └── index.html                  # Dashboard UI
│
├── static/
│   ├── style.css                   # Styling
│   └── dashboard.js                # Frontend logic
│
└── Data Files:
    ├── NIRF Ranking 2016-2025.csv  # (10 files)
    ├── institutions_data.csv
    ├── document_submissions.csv
    ├── approval_decisions.csv
    ├── compliance_checklist.csv
    └── compliance_rules.csv
```

---

## 🚨 TROUBLESHOOTING

**Issue:** Server won't start  
**Solution:** Check port 5000 is free: `netstat -ano | findstr :5000`

**Issue:** Imports fail  
**Solution:** Install requirements: `pip install flask pandas scikit-learn openpyxl`

**Issue:** 404 errors on endpoints  
**Solution:** Use `/api/institutions_list` to get valid institution IDs

**Issue:** Slow performance  
**Solution:** Data is loaded in RAM. For datasets >100MB, use a database

---

## 🎯 KEY FEATURES

| Feature | Status | Usage |
|---------|--------|-------|
| NIRF Analysis | ✅ | `/api/top_institutions` |
| Search | ✅ | `/api/search?q=term` |
| Comparisons | ✅ | `/api/compare?id1=X&id2=Y` |
| Compliance Tracking | ✅ | `/api/compliance_*` |
| AI Prediction | ✅ | `POST /api/predict` |
| Export Excel | ✅ | `/api/export/excel` |
| Export CSV | ✅ | `/api/export/csv` |
| Export PDF | ✅ | `/api/export/pdf` |
| Document Check | ✅ | `POST /api/document_check` |
| Batch Reports | ✅ | `/api/batch_report` |

---

## 📞 SUPPORT

For issues or questions:
1. Check IMPLEMENTATION_GUIDE.md (detailed docs)
2. Review test_api.py (example API calls)
3. Check Flask debug logs in terminal
4. Verify data files exist: `ls *.csv`

---

**🎉 You're all set! Start using EduAI now!**

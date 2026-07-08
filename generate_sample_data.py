import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import os

# Set random seed for reproducibility
np.random.seed(42)

# Define institution names and IDs
INSTITUTION_IDS = [f"INST{i:04d}" for i in range(1, 101)]
INSTITUTION_NAMES = [
    "Delhi University", "IIT Bombay", "IIT Delhi", "IIT Madras", "IIT Kanpur",
    "IIT Kharagpur", "IIT Roorkee", "NIT Trichy", "NIT Surathkal", "IIM Ahmedabad",
    "BITS Pilani", "Jawaharlal Nehru University", "University of Hyderabad",
    "Banaras Hindu University", "Manipal Academy", "VIT University", "SRM University",
    "Anna University", "Ashoka University", "FLAME University", "Shiv Nadar University",
    "O.P. Jindal Global University", "Christ University", "Symbiosis University",
    "ICFAI University", "Amrita Vishwa Vidyapeetham", "Lovely Professional University",
    "Chandigarh University", "Graphic Era University", "Thapar University",
    "Nirma University", "SVNIT Surat", "Visvesvaraya Technological University",
    "Academy of Technology", "Rajasthan Technical University", "Punjab Technical University",
    "Maharashtra Institute of Technology", "KL University", "CMR University",
    "Vignan's University", "Koneru Lakshmaiah University", "Gitam University",
    "Vellore Institute of Technology", "Sri Venkateswara University", "University of Delhi",
    "University of Mumbai", "University of Pune", "Aligarh Muslim University",
    "Calcutta University", "University of Madras", "University of Kerala",
    "Gujarat University", "Kurukshetra University", "Panjab University",
    "Lucknow University", "Banaras Hindu University", "Meerut University",
    "Osmania University", "University of Rajasthan", "Ranchi University",
    "University of Allahabad", "Magadh University", "University of Patna",
    "North Bengal University", "Jadavpur University", "University of Calcutta",
    "Andhra University", "Acharya Nagarjuna University", "Sri Padmavati Mahila University",
    "Annamalai University", "Bharathiar University", "Bharathidasan University",
    "Periyar University", "University of Madras", "Pondicherry University",
    "Dravidian University", "Kakatiya University", "Osmania University",
    "University of Hyderabad", "English and Foreign Languages University",
    "University of Jammu", "Kashmir University", "Himachal Pradesh University",
    "Punjabi University", "Guru Nanak Dev University", "Panjab University",
    "Thapar University", "Chandigarh University", "Shobhit University",
    "Graphic Era University", "Uttarakhand Technical University", "APJ Abdul Kalam",
]

CITIES = [
    "Delhi", "Mumbai", "Bangalore", "Hyderabad", "Chennai", "Pune", "Kolkata",
    "Ahmedabad", "Chandigarh", "Jaipur", "Lucknow", "Kanpur", "Indore", "Nagpur"
]

STATES = [
    "Delhi", "Maharashtra", "Karnataka", "Telangana", "Tamil Nadu", "Haryana",
    "West Bengal", "Gujarat", "Punjab", "Rajasthan", "Uttar Pradesh", "Madhya Pradesh",
    "Odisha", "Kerala", "Andhra Pradesh"
]

DOCUMENTS = [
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
    "Minority Status Certificate",
    "Annual Report"
]

VERIFICATION_STATUS = ["Submitted", "Approved", "Pending Review", "Under Verification", "Rejected", "Resubmission Required"]

def generate_institution_data():
    """Generate institutional profile data"""
    data = []
    for i, inst_id in enumerate(INSTITUTION_IDS):
        data.append({
            'Institute_ID': inst_id,
            'Institute_Name': INSTITUTION_NAMES[i % len(INSTITUTION_NAMES)],
            'City': np.random.choice(CITIES),
            'State': np.random.choice(STATES),
            'Category': np.random.choice(['University', 'College', 'Technical Institute']),
            'Established_Year': np.random.randint(1950, 2020),
            'Faculty_Count': np.random.randint(50, 500),
            'PhD_Faculty': np.random.randint(5, 100),
            'Student_Count': np.random.randint(200, 5000),
            'Lab_Facilities_Count': np.random.randint(5, 50),
            'Library_Books': np.random.randint(5000, 200000),
            'Hostel_Capacity': np.random.randint(100, 1000),
            'Placements_%': np.random.uniform(40, 100),
            'Higher_Ed_%': np.random.uniform(20, 80),
            'Publications': np.random.randint(10, 500),
            'Patents': np.random.randint(0, 50)
        })
    return pd.DataFrame(data)

def generate_document_data():
    """Generate document submission records"""
    data = []
    start_date = datetime(2024, 1, 1)
    for inst_id in INSTITUTION_IDS:
        for doc in DOCUMENTS:
            submission_date = start_date + timedelta(days=np.random.randint(0, 365))
            verification_date = submission_date + timedelta(days=np.random.randint(5, 60)) if np.random.random() > 0.3 else None
            
            data.append({
                'Institute_ID': inst_id,
                'Document_Name': doc,
                'Submission_Date': submission_date.strftime('%Y-%m-%d'),
                'Verification_Status': np.random.choice(VERIFICATION_STATUS),
                'Verification_Date': verification_date.strftime('%Y-%m-%d') if verification_date else '',
                'Remarks': 'No issues' if np.random.random() > 0.2 else 'Requires resubmission'
            })
    return pd.DataFrame(data)

def generate_approval_decisions():
    """Generate historical approval/rejection decisions"""
    data = []
    start_date = datetime(2023, 1, 1)
    for i, inst_id in enumerate(INSTITUTION_IDS):
        nirf_score = np.random.uniform(30, 95)
        doc_compliance = np.random.uniform(40, 100)
        approval_score = (nirf_score * 0.6 + doc_compliance * 0.4)
        
        if approval_score >= 85:
            decision = "Approved"
            recommendation = "Strongly Recommended for Approval"
        elif approval_score >= 70:
            decision = "Approved"
            recommendation = "Recommended for Approval"
        elif approval_score >= 60:
            decision = "Conditional"
            recommendation = "Conditional Approval – Requires Improvement"
        else:
            decision = "Rejected"
            recommendation = "Not Recommended – Significant Improvements Required"
        
        decision_date = start_date + timedelta(days=np.random.randint(0, 365*2))
        
        data.append({
            'Institute_ID': inst_id,
            'Decision_Date': decision_date.strftime('%Y-%m-%d'),
            'NIRF_Score': round(nirf_score, 2),
            'Document_Compliance_%': round(doc_compliance, 2),
            'Approval_Score': round(approval_score, 2),
            'Decision': decision,
            'Recommendation': recommendation,
            'Reviewer_Comments': 'Standard approval' if np.random.random() > 0.5 else 'Needs improvement in research',
            'Appeal_Status': np.random.choice(['None', 'Pending', 'Approved', 'Rejected'], p=[0.8, 0.1, 0.07, 0.03])
        })
    return pd.DataFrame(data)

def generate_compliance_checklist():
    """Generate institution-wise compliance status"""
    data = []
    for inst_id in INSTITUTION_IDS:
        completed = np.random.randint(8, 16)
        data.append({
            'Institute_ID': inst_id,
            'Total_Required_Documents': 15,
            'Documents_Completed': completed,
            'Documents_Pending': 15 - completed,
            'Completion_%': round((completed / 15) * 100, 2),
            'Status': 'Compliant' if completed >= 12 else 'Partial' if completed >= 8 else 'Non-Compliant',
            'Last_Updated': (datetime.now() - timedelta(days=np.random.randint(0, 30))).strftime('%Y-%m-%d')
        })
    return pd.DataFrame(data)

def generate_compliance_rules():
    """Generate UGC/AICTE compliance rules"""
    data = [
        {'Rule_ID': 'R001', 'Category': 'University', 'Minimum_NIRF_Score': 40, 'Minimum_Approval_Rate': 70, 'Max_Response_Days': 60},
        {'Rule_ID': 'R002', 'Category': 'Technical_Institute', 'Minimum_NIRF_Score': 35, 'Minimum_Approval_Rate': 75, 'Max_Response_Days': 45},
        {'Rule_ID': 'R003', 'Category': 'College', 'Minimum_NIRF_Score': 30, 'Minimum_Approval_Rate': 80, 'Max_Response_Days': 30},
        {'Rule_ID': 'R004', 'Category': 'Affiliated_College', 'Minimum_NIRF_Score': 25, 'Minimum_Approval_Rate': 85, 'Max_Response_Days': 20},
        {'Rule_ID': 'R005', 'Category': 'All', 'Min_Faculty_PhD_%': 20, 'Min_Library_Books': 5000, 'Min_Lab_Facilities': 5},
    ]
    return pd.DataFrame(data)

def main():
    """Generate all sample datasets"""
    output_folder = os.path.dirname(os.path.abspath(__file__))
    
    print("Generating sample datasets...")
    
    # Generate datasets
    df_institutions = generate_institution_data()
    df_documents = generate_document_data()
    df_approvals = generate_approval_decisions()
    df_compliance = generate_compliance_checklist()
    df_rules = generate_compliance_rules()
    
    # Save to CSV
    df_institutions.to_csv(os.path.join(output_folder, 'institutions_data.csv'), index=False)
    df_documents.to_csv(os.path.join(output_folder, 'document_submissions.csv'), index=False)
    df_approvals.to_csv(os.path.join(output_folder, 'approval_decisions.csv'), index=False)
    df_compliance.to_csv(os.path.join(output_folder, 'compliance_checklist.csv'), index=False)
    df_rules.to_csv(os.path.join(output_folder, 'compliance_rules.csv'), index=False)
    
    print("✅ Sample datasets generated successfully!")
    print(f"\n📊 Generated Files:")
    print(f"  • institutions_data.csv - {len(df_institutions)} institutions")
    print(f"  • document_submissions.csv - {len(df_documents)} document records")
    print(f"  • approval_decisions.csv - {len(df_approvals)} approval records")
    print(f"  • compliance_checklist.csv - {len(df_compliance)} compliance records")
    print(f"  • compliance_rules.csv - {len(df_rules)} rules")

if __name__ == "__main__":
    main()

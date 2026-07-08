import glob
import os
from datetime import datetime

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import StandardScaler


NIRF_COLS = ['Institute ID', 'Institute Name', 'TLR', 'RPC', 'GO', 'OI', 'PERCEPTION', 'City', 'State', 'Score', 'Rank']
SCORE_COLS = ['TLR', 'RPC', 'GO', 'OI', 'PERCEPTION']


class InstitutionPerformanceTracker:
    """
    AI-based tracking system for monitoring and analyzing institutional performance
    for UGC/AICTE approval processes using NIRF ranking data (2016-2025).
    """

    def __init__(self):
        self.scaler = StandardScaler()
        self.performance_model = RandomForestRegressor(n_estimators=100, random_state=42)
        self.nirf_data = {}       # {year: DataFrame}
        self.combined_data = None

    # ------------------------------------------------------------------
    # Data loading
    # ------------------------------------------------------------------

    def load_nirf_data(self, folder='.'):
        """Load all NIRF ranking CSVs from the given folder."""
        pattern = os.path.join(folder, 'NIRF*.csv')
        files = sorted(glob.glob(pattern))

        if not files:
            print("No NIRF CSV files found.")
            return False

        frames = []
        for fp in files:
            # Extract year from filename
            year = ''.join(filter(str.isdigit, os.path.basename(fp)))[-4:]
            try:
                df = pd.read_csv(fp, usecols=lambda c: c in NIRF_COLS)
                df['Year'] = int(year)
                self.nirf_data[int(year)] = df
                frames.append(df)
                print(f"  Loaded {os.path.basename(fp)}: {len(df)} institutions")
            except Exception as e:
                print(f"  Error loading {fp}: {e}")

        if frames:
            self.combined_data = pd.concat(frames, ignore_index=True)
            print(f"\nTotal records loaded: {len(self.combined_data)}")
            return True
        return False

    # ------------------------------------------------------------------
    # Performance indicators
    # ------------------------------------------------------------------

    def calculate_performance_indicators(self, institute_id):
        """Calculate performance indicators for an institution across all years."""
        if self.combined_data is None:
            print("No data loaded. Call load_nirf_data() first.")
            return None

        inst_df = self.combined_data[self.combined_data['Institute ID'] == institute_id]
        if inst_df.empty:
            print(f"Institution '{institute_id}' not found.")
            return None

        latest = inst_df.sort_values('Year').iloc[-1]
        name = latest.get('Institute Name', institute_id)

        scores = {col: float(latest[col]) for col in SCORE_COLS if col in latest}
        weights = [0.30, 0.20, 0.20, 0.15, 0.15]
        overall = sum(s * w for s, w in zip(scores.values(), weights))

        return {
            'institute_id': institute_id,
            'institute_name': name,
            'year': int(latest['Year']),
            'nirf_score': float(latest.get('Score', 0)),
            'nirf_rank': int(latest.get('Rank', 0)),
            **scores,
            'overall_score': round(overall, 2),
        }

    # ------------------------------------------------------------------
    # Document sufficiency (placeholder — no document data in NIRF)
    # ------------------------------------------------------------------

    def analyze_document_sufficiency(self, institute_id, required_documents):
        """Analyze document sufficiency for an institution."""
        submitted_docs = self._get_submitted_documents(institute_id)
        matching = set(required_documents) & set(submitted_docs)
        return {
            'institute_id': institute_id,
            'total_required': len(required_documents),
            'total_submitted': len(submitted_docs),
            'matching_documents': len(matching),
            'sufficiency_percentage': (len(matching) / len(required_documents)) * 100 if required_documents else 0,
            'missing_documents': list(set(required_documents) - set(submitted_docs)),
        }

    def _get_submitted_documents(self, institute_id):
        return []

    # ------------------------------------------------------------------
    # Report generation
    # ------------------------------------------------------------------

    def generate_performance_report(self, institute_id):
        """Generate a comprehensive performance report for an institution."""
        indicators = self.calculate_performance_indicators(institute_id)
        if indicators is None:
            return None

        return {
            'institute_id': institute_id,
            'institute_name': indicators['institute_name'],
            'report_date': datetime.now().strftime('%Y-%m-%d'),
            'performance_indicators': indicators,
            'recommendation': self._generate_recommendation(indicators['overall_score']),
            'areas_of_improvement': self._identify_improvement_areas(indicators),
        }

    def _generate_recommendation(self, overall_score):
        if overall_score >= 85:
            return "Strongly Recommended for Approval"
        elif overall_score >= 70:
            return "Recommended for Approval"
        elif overall_score >= 60:
            return "Conditional Approval - Requires Improvement"
        return "Not Recommended - Significant Improvements Required"

    def _identify_improvement_areas(self, indicators):
        threshold = 70
        return [
            {'metric': k, 'current_score': v, 'required_improvement': round(threshold - v, 2)}
            for k, v in indicators.items()
            if k in SCORE_COLS and v < threshold
        ]

    # ------------------------------------------------------------------
    # Historical trends
    # ------------------------------------------------------------------

    def track_historical_trends(self, institute_id):
        """Track NIRF score and rank trends for an institution over the years."""
        if self.combined_data is None:
            return None

        inst_df = (self.combined_data[self.combined_data['Institute ID'] == institute_id]
                   .sort_values('Year')[['Year', 'Score', 'Rank']])

        if inst_df.empty:
            print(f"No data for '{institute_id}'")
            return None

        scores = inst_df['Score'].tolist()
        growth = ((scores[-1] - scores[0]) / scores[0] * 100) if len(scores) > 1 and scores[0] else 0

        return {
            'institute_id': institute_id,
            'trend_data': inst_df.to_dict('records'),
            'growth_rate': round(growth, 2),
        }

    # ------------------------------------------------------------------
    # Batch analysis
    # ------------------------------------------------------------------

    def batch_analysis(self, institute_ids):
        """Perform batch analysis for multiple institutions."""
        results = [self.generate_performance_report(iid) for iid in institute_ids]
        results = [r for r in results if r]
        return pd.DataFrame(results)

    # ------------------------------------------------------------------
    # Visualizations
    # ------------------------------------------------------------------

    def visualize_performance(self, institute_id):
        """Bar chart of NIRF sub-scores for an institution."""
        indicators = self.calculate_performance_indicators(institute_id)
        if indicators is None:
            return

        metrics = SCORE_COLS
        scores = [indicators.get(m, 0) for m in metrics]

        fig, ax = plt.subplots(figsize=(10, 6))
        bars = ax.bar(metrics, scores, color='steelblue')
        ax.set_ylim(0, 100)
        ax.set_xlabel('Performance Metrics')
        ax.set_ylabel('Score')
        ax.set_title(f"Performance Analysis\n{indicators['institute_name']} ({indicators['year']})")
        for bar, score in zip(bars, scores):
            ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 1,
                    f'{score:.1f}', ha='center', va='bottom', fontsize=9)
        plt.tight_layout()
        plt.savefig(f"performance_{institute_id.replace('/', '_')}.png", dpi=150)
        plt.show()

    def visualize_rank_trend(self, institute_id):
        """Line chart of rank over years (lower rank = better)."""
        trends = self.track_historical_trends(institute_id)
        if not trends:
            return

        df = pd.DataFrame(trends['trend_data'])
        fig, ax1 = plt.subplots(figsize=(10, 5))

        ax1.plot(df['Year'], df['Score'], marker='o', color='steelblue', label='Score')
        ax1.set_xlabel('Year')
        ax1.set_ylabel('NIRF Score', color='steelblue')
        ax1.tick_params(axis='y', labelcolor='steelblue')

        ax2 = ax1.twinx()
        ax2.plot(df['Year'], df['Rank'], marker='s', color='tomato', linestyle='--', label='Rank')
        ax2.set_ylabel('NIRF Rank (lower = better)', color='tomato')
        ax2.tick_params(axis='y', labelcolor='tomato')
        ax2.invert_yaxis()

        plt.title(f"NIRF Trend — {institute_id}\nGrowth rate: {trends['growth_rate']}%")
        fig.tight_layout()
        plt.savefig(f"trend_{institute_id.replace('/', '_')}.png", dpi=150)
        plt.show()

    def visualize_top_institutions(self, year=2025, top_n=10):
        """Horizontal bar chart of top N institutions for a given year."""
        if year not in self.nirf_data:
            available = sorted(self.nirf_data.keys())
            year = available[-1]
            print(f"Year not found, using {year}")

        df = self.nirf_data[year].nsmallest(top_n, 'Rank')

        fig, ax = plt.subplots(figsize=(12, 6))
        colors = sns.color_palette('Blues_d', len(df))
        ax.barh(df['Institute Name'], df['Score'], color=colors)
        ax.set_xlabel('NIRF Score')
        ax.set_title(f'Top {top_n} Institutions — NIRF {year}')
        ax.invert_yaxis()
        plt.tight_layout()
        plt.savefig(f"top_{top_n}_{year}.png", dpi=150)
        plt.show()

    def visualize_score_distribution(self, year=2025):
        """Distribution of NIRF scores for a given year."""
        if year not in self.nirf_data:
            year = sorted(self.nirf_data.keys())[-1]

        df = self.nirf_data[year]
        fig, ax = plt.subplots(figsize=(10, 5))
        sns.histplot(df['Score'].dropna(), bins=20, kde=True, ax=ax, color='steelblue')
        ax.set_xlabel('NIRF Score')
        ax.set_title(f'Score Distribution — NIRF {year}')
        plt.tight_layout()
        plt.savefig(f"score_dist_{year}.png", dpi=150)
        plt.show()

    # ------------------------------------------------------------------
    # ML: predict score from sub-scores
    # ------------------------------------------------------------------

    def train_score_predictor(self):
        """Train a RandomForest to predict NIRF Score from sub-scores."""
        df = self.combined_data.dropna(subset=SCORE_COLS + ['Score'])
        X = df[SCORE_COLS].values
        y = df['Score'].values
        X_scaled = self.scaler.fit_transform(X)
        self.performance_model.fit(X_scaled, y)
        print("Score predictor trained.")

    def predict_score(self, tlr, rpc, go, oi, perception):
        """Predict NIRF score given sub-scores."""
        X = self.scaler.transform([[tlr, rpc, go, oi, perception]])
        return round(float(self.performance_model.predict(X)[0]), 2)

    # ------------------------------------------------------------------
    # Export
    # ------------------------------------------------------------------

    def export_report(self, report, filepath='report.csv'):
        """Export a report dict or DataFrame to CSV."""
        if isinstance(report, pd.DataFrame):
            report.to_csv(filepath, index=False)
        else:
            pd.DataFrame([report]).to_csv(filepath, index=False)
        print(f"Report saved to {filepath}")


# ======================================================================
# Demo
# ======================================================================

if __name__ == '__main__':
    tracker = InstitutionPerformanceTracker()

    print("=== Loading NIRF Data ===")
    tracker.load_nirf_data(folder='.')

    # Pick a real institute ID from the data
    sample_id = tracker.combined_data['Institute ID'].iloc[0]
    print(f"\nSample Institute ID: {sample_id}")

    print("\n=== Performance Indicators ===")
    indicators = tracker.calculate_performance_indicators(sample_id)
    if indicators:
        for k, v in indicators.items():
            print(f"  {k}: {v}")

    print("\n=== Performance Report ===")
    report = tracker.generate_performance_report(sample_id)
    if report:
        print(f"  Recommendation: {report['recommendation']}")
        print(f"  Areas of improvement: {report['areas_of_improvement']}")

    print("\n=== Historical Trends ===")
    trends = tracker.track_historical_trends(sample_id)
    if trends:
        print(f"  Growth rate: {trends['growth_rate']}%")
        for row in trends['trend_data']:
            print(f"    {row}")

    print("\n=== Training Score Predictor ===")
    tracker.train_score_predictor()
    pred = tracker.predict_score(tlr=80, rpc=75, go=70, oi=65, perception=90)
    print(f"  Predicted NIRF Score: {pred}")

    print("\n=== Visualizations ===")
    tracker.visualize_performance(sample_id)
    tracker.visualize_rank_trend(sample_id)
    tracker.visualize_top_institutions(year=2025, top_n=10)
    tracker.visualize_score_distribution(year=2025)

    print("\n=== Batch Analysis (top 3 institutes) ===")
    top3 = tracker.nirf_data[2025].nsmallest(3, 'Rank')['Institute ID'].tolist()
    batch_df = tracker.batch_analysis(top3)
    print(batch_df[['institute_id', 'institute_name', 'recommendation']].to_string(index=False))

    tracker.export_report(batch_df, 'batch_report.csv')
    print("\nDone.")

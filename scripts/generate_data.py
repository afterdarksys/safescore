import random
import csv
import sys
import os

# Add parent directory to path to import safescore
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from safescore.models import SafeScoreReport, ProviderReport, ScoreCategory, ProviderStatus
from safescore.ml import FeatureExtractor

def generate_random_report(target_id: int) -> SafeScoreReport:
    providers = ["GoogleSafeBrowsing", "URLhaus", "APIVoid", "SenderScore", "MXToolbox"]
    provider_reports = []
    
    # 20% chance of being malicious
    is_malicious = random.random() < 0.2
    
    for p in providers:
        if is_malicious and p in ["GoogleSafeBrowsing", "URLhaus"] and random.random() < 0.8:
            score = 0
        elif is_malicious:
            score = random.randint(0, 60)
        else:
            score = random.randint(60, 100)
            
        provider_reports.append(ProviderReport(
            name=p,
            normalized_score=score,
            category=ScoreCategory.SAFE if score > 90 else ScoreCategory.HIGH_RISK, # Simplification
            status=ProviderStatus.ACTIVE
        ))
        
    # Approximate composite
    scores = [p.normalized_score for p in provider_reports]
    composite = sum(scores) // len(scores)
    
    return SafeScoreReport(
        target=f"example-{target_id}.com",
        composite_score=composite,
        composite_category=ScoreCategory.SAFE, # Dummy
        providers=provider_reports
    )

def main():
    extractor = FeatureExtractor()
    
    with open('training_data.csv', 'w', newline='') as csvfile:
        writer = csv.writer(csvfile)
        # Header: 6 features + label
        writer.writerow(['f1', 'f2', 'f3', 'f4', 'f5', 'f6', 'label'])
        
        for i in range(1000):
            report = generate_random_report(i)
            features = extractor.extract(report)
            
            # Define label logic: 1 if malicious, 0 if safe
            # Use the same logic as generation: if any critical is 0 or low composite
            is_risky = 0
            
            # Check criticals (Google=0, URLhaus=1 in feature vector? No order is fixed in ml.py)
            # ml.py: [Google, URLhaus, APIVoid, Sender, MX, Composite]
            if features[0] == 0 or features[1] == 0 or features[5] < 50:
                is_risky = 1
                
            row = list(features) + [is_risky]
            writer.writerow(row)

    print("Generated training_data.csv with 1000 samples.")

if __name__ == "__main__":
    main()

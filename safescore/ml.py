import numpy as np
from typing import List, Dict, Any
import torch
import torch.nn as nn
from sklearn.ensemble import IsolationForest
from safescore.models import SafeScoreReport

class FeatureExtractor:
    """
    Extracts numerical features from a SafeScoreReport for ML processing.
    """
    def extract(self, report: SafeScoreReport) -> np.ndarray:
        # Features: [Google_Score, URLhaus_Score, APIVoid_Score, SenderScore, MXToolbox_Score, Composite_Score]
        # We need a fixed order.
        
        provider_map = {p.name: p.normalized_score for p in report.providers}
        
        features = [
            provider_map.get("GoogleSafeBrowsing", 50), # Default 50 (neutral) if missing
            provider_map.get("URLhaus", 50),
            provider_map.get("APIVoid", 50),
            provider_map.get("SenderScore", 50),
            provider_map.get("MXToolbox", 50),
            report.composite_score
        ]
        
        return np.array(features, dtype=float)

class AnomalyDetector:
    """
    Uses Scikit-Learn Isolation Forest to detect anomalous scoring patterns.
    """
    def __init__(self):
        self.model = IsolationForest(random_state=42)
        self.is_fitted = False

    def train(self, data: np.ndarray):
        """
        Train the anomaly detector on a batch of feature vectors.
        """
        self.model.fit(data)
        self.is_fitted = True

    def predict(self, features: np.ndarray) -> int:
        """
        Returns -1 for anomaly, 1 for normal.
        """
        if not self.is_fitted:
            # Default to normal if not fitted
            return 1
        return self.model.predict(features.reshape(1, -1))[0]

class DeepRiskNet(nn.Module):
    """
    A simple PyTorch Neural Network for risk classification (Example).
    """
    def __init__(self, input_size=6, hidden_size=16, num_classes=1):
        super(DeepRiskNet, self).__init__()
        self.fc1 = nn.Linear(input_size, hidden_size)
        self.relu = nn.ReLU()
        self.fc2 = nn.Linear(hidden_size, num_classes)
        self.sigmoid = nn.Sigmoid()

    def forward(self, x):
        out = self.fc1(x)
        out = self.relu(out)
        out = self.fc2(out)
        out = self.sigmoid(out) # Apply sigmoid for BCELoss
        return out

class MLManager:
    def __init__(self):
        self.extractor = FeatureExtractor()
        self.anomaly_detector = AnomalyDetector()
        
        # Initialize torch model
        self.risk_net = DeepRiskNet()
        
        # Load trained weights if available
        import os
        model_path = os.path.join(os.path.dirname(__file__), '..', 'models', 'safescore_net.pth')
        if os.path.exists(model_path):
            try:
                self.risk_net.load_state_dict(torch.load(model_path, map_location=torch.device('cpu')))
                print(f"Loaded trained model from {model_path}")
            except Exception as e:
                print(f"Failed to load model: {e}")
        else:
            print("No trained model found, using random initialization.")
            
        self.risk_net.eval() # Set to eval mode

    def analyze(self, report: SafeScoreReport) -> Dict[str, Any]:
        features = self.extractor.extract(report)
        
        # 1. Anomaly Detection
        is_anomaly = False
        if self.anomaly_detector.is_fitted:
            pred = self.anomaly_detector.predict(features)
            is_anomaly = (pred == -1)
            
        # 2. Deep Learning Prediction (Mock inference)
        # Convert numpy features to torch tensor
        tensor_features = torch.FloatTensor(features).unsqueeze(0)
        with torch.no_grad():
            output = self.risk_net(tensor_features)
            # Just getting raw logits/probs for demo
            
        return {
            "ml_features": features.tolist(),
            "is_anomaly": is_anomaly,
            "torch_output": output.tolist()
        }

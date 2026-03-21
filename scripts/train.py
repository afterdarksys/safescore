import sys
import os
import torch
import torch.nn as nn
import torch.optim as optim
import pandas as pd
import numpy as np
from torch.utils.data import Dataset, DataLoader

# Add parent directory to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from safescore.ml import DeepRiskNet

class SafeScoreDataset(Dataset):
    def __init__(self, csv_file):
        self.data = pd.read_csv(csv_file)
        self.features = self.data.iloc[:, :-1].values.astype(np.float32)
        self.labels = self.data.iloc[:, -1].values.astype(np.float32)

    def __len__(self):
        return len(self.data)

    def __getitem__(self, idx):
        return self.features[idx], self.labels[idx]

def train():
    print("Starting training...")
    
    # Check for GPU
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Using device: {device}")

    # Load Data
    data_path = 'training_data.csv'
    if not os.path.exists(data_path):
        # If running on vast, it might be in /workspace/data or just /workspace
        if os.path.exists('/workspace/training_data.csv'):
            data_path = '/workspace/training_data.csv'
        else:
            print("training_data.csv not found!")
            sys.exit(1)

    dataset = SafeScoreDataset(data_path)
    dataloader = DataLoader(dataset, batch_size=32, shuffle=True)

    # Initialize Model
    model = DeepRiskNet().to(device)
    criterion = nn.BCELoss()
    optimizer = optim.Adam(model.parameters(), lr=0.001)

    # Train Loop
    epochs = 10
    for epoch in range(epochs):
        model.train()
        total_loss = 0
        for features, labels in dataloader:
            features, labels = features.to(device), labels.to(device).unsqueeze(1)
            
            optimizer.zero_grad()
            outputs = model(features)
            loss = criterion(outputs, labels)
            loss.backward()
            optimizer.step()
            
            total_loss += loss.item()
        
        print(f"Epoch {epoch+1}/{epochs}, Loss: {total_loss/len(dataloader):.4f}")

    # Save Model
    os.makedirs('models', exist_ok=True)
    model_path = 'models/safescore_net.pth'
    torch.save(model.state_dict(), model_path)
    print(f"Model saved to {model_path}")

if __name__ == "__main__":
    train()

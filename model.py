import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
import pickle
import os

def train_model():
    """
    ===========================================================================
    AI SMART AGRICULTURE SYSTEM - MODEL EXPLANATION
    ===========================================================================
    
    1. What the model does:
       The model takes in soil nutrients (Nitrogen, Phosphorus, Potassium) and 
       environmental factors (Temperature, Humidity, pH value, Rainfall) to 
       predict the most suitable and profitable crop to grow.

    2. Why RandomForest is used:
       RandomForestClassifier is an ensemble learning method. We use it because:
       - It builds multiple decision trees and merges them to get a more accurate
         and stable prediction.
       - It is highly resistant to overfitting compared to individual decision trees.
       - It handles non-linear relationships well (like how temperature and rainfall 
         interact with crop growth).
         
    3. How predictions are made:
       - We first load the historical dataset (`crop_data.csv`).
       - We train the RandomForest model using features (N, P, K, temp, humidity, ph, rainfall)
         against the target labels (crop types).
       - When new user data comes in, the trained model feeds it into its forest 
         of decision trees.
       - Each tree 'votes' for a crop, and the one with the majority vote becomes 
         the final prediction!
    ===========================================================================
    """
    
    data_path = os.path.join(os.path.dirname(__file__), 'dataset', 'crop_data.csv')
    df = pd.read_csv(data_path)
    
    # Features and Target
    X = df[['N', 'P', 'K', 'temperature', 'humidity', 'ph', 'rainfall']]
    y = df['label']
    
    # Train/Test Split (best practice)
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    
    # Initialize and Train
    rf_model = RandomForestClassifier(n_estimators=100, random_state=42)
    
    # Ensure warnings aren't an issue for feature names
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        rf_model.fit(X_train, y_train)
    
    # Save Model
    model_path = os.path.join(os.path.dirname(__file__), 'model.pkl')
    with open(model_path, 'wb') as f:
        pickle.dump(rf_model, f)
        
    print("AI Model Trained and Saved Successfully!")

def predict_crop(n, p, k, temp, humidity, ph, rainfall):
    """
    Loads the trained model and predicts the suitable crop.
    """
    model_path = os.path.join(os.path.dirname(__file__), 'model.pkl')
    if not os.path.exists(model_path):
        train_model()
        
    with open(model_path, 'rb') as f:
        model = pickle.load(f)
        
    # Ignore feature names warning
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        prediction = model.predict([[n, p, k, temp, humidity, ph, rainfall]])
        
    return prediction[0]

if __name__ == '__main__':
    train_model()

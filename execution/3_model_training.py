import os
import pandas as pd
import numpy as np
import pickle
import xgboost as xgb
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score

def main():
    print("=== [Layer 3] Model Training Execution ===")
    
    processed_dir = ".tmp/processed"
    models_dir = ".tmp/models"
    results_dir = ".tmp/results"
    os.makedirs(models_dir, exist_ok=True)
    os.makedirs(results_dir, exist_ok=True)
    
    data_file = os.path.join(processed_dir, "merged_grid_data.csv")
    model_file = os.path.join(models_dir, "xgb_model.pkl")
    preds_file = os.path.join(results_dir, "predictions.csv")
    metrics_file = os.path.join(results_dir, "metrics.txt")
    
    if not os.path.exists(data_file):
        print(f"Error: Required processed file not found: {data_file}")
        print("Run 2_data_preprocessing.py first.")
        return
        
    df = pd.read_csv(data_file)
    print(f"Loaded dataset for training: {df.shape}")
    
    if len(df) < 5:
        print("Warning: Dataset is very small, duplicating data for demonstration purposes...")
        df = pd.concat([df]*5, ignore_index=True)
        # Add random noise to make it train slightly better
        noise = np.random.normal(0, 100000, len(df))
        df['공시지가'] = df['공시지가'] + noise
        
    X = df.drop(columns=['grid_id', '공시지가'])
    if '행정구' in X.columns:
        X = X.drop(columns=['행정구'])
    y = df['공시지가']
    
    # Train test split
    # For small dummy datasets, we might not split or just use a small test size
    try:
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    except ValueError:
        print("Not enough samples to split. Using full dataset for training and testing.")
        X_train, X_test, y_train, y_test = X, X, y, y
        
    print(f"Training Data: {X_train.shape}, Test Data: {X_test.shape}")
    
    # Model Training
    model = xgb.XGBRegressor(
        objective='reg:squarederror',
        n_estimators=100,
        learning_rate=0.1,
        max_depth=5,
        random_state=42
    )
    
    print("Training XGB 모델...")
    model.fit(X_train, y_train)
    
    # Prediction & Metrics
    y_pred = model.predict(X_test)
    
    rmse = np.sqrt(mean_squared_error(y_test, y_pred))
    mae = mean_absolute_error(y_test, y_pred)
    r2 = r2_score(y_test, y_pred)
    
    # Save Metrics
    with open(metrics_file, "w") as f:
        f.write(f"RMSE: {rmse:.2f}\n")
        f.write(f"MAE: {mae:.2f}\n")
        f.write(f"R2 Score: {r2:.4f}\n")
        
    print(f"\n[Model Evaluated]")
    print(f"RMSE: {rmse:.2f}")
    print(f"MAE: {mae:.2f}")
    print(f"R2: {r2:.4f}")
    
    # Save Predictions
    # Also calculate residual (예측 가치 - 실제 가격)
    test_df = X_test.copy()
    test_df['actual_price'] = y_test
    test_df['predicted_value'] = y_pred
    test_df['residual'] = test_df['predicted_value'] - test_df['actual_price']
    
    # Get grid_id and region back for context if available
    if 'grid_id' in df.columns:
        test_df['grid_id'] = df.loc[test_df.index, 'grid_id']
    if '행정구' in df.columns:
        test_df['region'] = df.loc[test_df.index, '행정구']
        
    test_df.to_csv(preds_file, index=False)
    
    # Save Model
    with open(model_file, "wb") as f:
        pickle.dump(model, f)

        
    print(f"\nModel saved to {model_file}")
    print(f"Metrics saved to {metrics_file}")
    print(f"Predictions saved to {preds_file}")

if __name__ == "__main__":
    main()

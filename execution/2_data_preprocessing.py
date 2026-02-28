import os
import pandas as pd
import numpy as np

def main():
    print("=== [Layer 3] Data Preprocessing & Grid Mapping Execution ===")
    
    raw_dir = ".tmp/raw"
    processed_dir = ".tmp/processed"
    os.makedirs(processed_dir, exist_ok=True)
    
    store_file = os.path.join(raw_dir, "store_info_sample.csv")
    land_file = os.path.join(raw_dir, "land_price_sample.csv")
    out_file = os.path.join(processed_dir, "merged_grid_data.csv")
    
    if not os.path.exists(store_file) or not os.path.exists(land_file):
        print(f"Error: Required raw files not found in {raw_dir}. Run 1_data_acquisition.py first.")
        return
        
    store_df = pd.read_csv(store_file)
    land_df = pd.read_csv(land_file)
    
    print(f"Loaded {len(store_df)} stores and {len(land_df)} land price points.")
    
    # For a real implementation, we would use geopandas to create a 500m x 500m grid.
    # Here, we simulate creating grid IDs by rounding coordinates for the sample data.
    store_df['grid_lat'] = store_df['위도'].round(2)
    store_df['grid_lon'] = store_df['경도'].round(2)
    store_df['grid_id'] = store_df['grid_lat'].astype(str) + "_" + store_df['grid_lon'].astype(str)
    
    land_df['grid_lat'] = land_df['위도'].round(2)
    land_df['grid_lon'] = land_df['경도'].round(2)
    land_df['grid_id'] = land_df['grid_lat'].astype(str) + "_" + land_df['grid_lon'].astype(str)
    
    # Feature Engineering: Extract major brands
    brands = ['스타벅스', '올리브영', '다이소', '맥도날드', '편의점']
    for brand in brands:
        store_df[f'count_{brand}'] = store_df['상호명'].apply(lambda x: 1 if brand in str(x) else 0)
        
    # Aggregate by grid
    grid_features = store_df.groupby('grid_id')[[f'count_{b}' for b in brands]].sum().reset_index()
    
    # Extract region for each grid. Just take the first reported region for the grid.
    if '행정구' in store_df.columns:
        grid_regions = store_df.groupby('grid_id')['행정구'].first().reset_index()
        grid_features = pd.merge(grid_features, grid_regions, on='grid_id', how='left')
    else:
        grid_features['행정구'] = 'Unknown'

    grid_prices = land_df.groupby('grid_id')['공시지가'].mean().reset_index()
    
    # Merge datasets
    merged = pd.merge(grid_features, grid_prices, on='grid_id', how='inner')
    
    merged.to_csv(out_file, index=False)
    print(f"Data merged and saved to {out_file} (Shape: {merged.shape})")

if __name__ == "__main__":
    main()

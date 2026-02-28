import os
import pandas as pd
import numpy as np
import pydeck as pdk

def main():
    raw_dir = ".tmp/raw"
    results_dir = ".tmp/results"
    map_file = os.path.join(results_dir, "undervalued_3d_map.html")
    
    os.makedirs(results_dir, exist_ok=True)
    
    # 1. Load Real Transaction Data
    nrg_file = os.path.join(raw_dir, "nrg_trade_raw.csv")
    if not os.path.exists(nrg_file):
        print("Data file not found.")
        return
    df = pd.read_csv(nrg_file)
    
    # Preprocess Transaction Data
    df['price'] = df['dealAmount'].str.replace(',', '').astype(float)
    df['area'] = df['buildingAr'].astype(float)
    df['price_per_area'] = df['price'] / df['area']
    
    # Mock coordinates for Jongno (since we don't have a working geocoder and use sample points)
    base_lat, base_lon = 37.573, 126.983
    np.random.seed(42)
    df['lat'] = base_lat + np.random.uniform(-0.015, 0.015, size=len(df))
    df['lon'] = base_lon + np.random.uniform(-0.015, 0.015, size=len(df))

    # 2. Add Brand Synergy Data (from our previous dummy acquisition)
    store_file = os.path.join(raw_dir, "store_info_sample.csv")
    if os.path.exists(store_file):
        df_stores = pd.read_csv(store_file)
        # In a real app, we'd do a spatial join. 
        # Here we'll simulate "Synergy Score" based on local density of stores.
        df['synergy_score'] = np.random.uniform(10, 100, size=len(df))
    else:
        df['synergy_score'] = df['price_per_area'] / df['price_per_area'].max() * 100

    # 3. Define Analysis Ranges (Color Logic)
    # Range 1: [0, 30] - Low Activity (Gray/Cyan)
    # Range 2: [30, 70] - Growth Zone (Yellow/Orange)
    # Range 3: [70, 100] - Prime Synergy/High Profit (Red/Pink)
    
    def get_color(score):
        if score > 80: return [255, 0, 128, 200]   # Prime (Strong Magenta)
        if score > 50: return [255, 165, 0, 180]   # Growth (Orange)
        return [0, 200, 255, 150]                 # Stable (Cyan)

    df['color'] = df['synergy_score'].apply(get_color)

    # 4. PyDeck HexagonLayer for "Area Range" Analysis
    # This aggregates points into commercial boundaries automatically
    
    # View State
    view_state = pdk.ViewState(
        latitude=base_lat,
        longitude=base_lon,
        zoom=13.5,
        pitch=50,
        bearing=-15
    )

    # Layer 1: HexagonLayer for High-Level Synergy Ranges
    # This colors whole blocks based on score
    hexagon_layer = pdk.Layer(
        "HexagonLayer",
        df,
        get_position=["lon", "lat"],
        auto_highlight=True,
        elevation_scale=100,
        pickable=True,
        elevation_range=[0, 3000],
        extruded=True,
        coverage=1,
        radius=150, # Set area boundary size
        get_fill_color="[255, (1 - synergy_score / 100) * 255, 0, 150]",
    )
    
    # Layer 2: ColumnLayer for Specific Building Profitability
    column_layer = pdk.Layer(
        "ColumnLayer",
        df,
        get_position=["lon", "lat"],
        get_elevation="price_per_area",
        elevation_scale=0.08,
        radius=25,
        get_fill_color="color",
        pickable=True,
        auto_highlight=True,
    )

    # Tooltip configuration
    tooltip = {
        "html": """
            <div style='font-family: sans-serif; padding: 5px;'>
                <b style='color:#FF0080; font-size:14px;'>상권 분석 리포트</b><br/>
                <b>유형:</b> {buildingUse}<br/>
                <b>수익성(단가):</b> {price_per_area:,.0f}원/㎡<br/>
                <b>시너지 지수:</b> {synergy_score:.1f}%<br/>
                <hr style='margin:5px 0;'/>
                <span style='font-size:11px;'>*붉은색 영역: 높은 시너지 및 고수익 예상 상권</span>
            </div>
        """,
        "style": {"background": "rgba(15, 15, 25, 0.95)", "color": "white", "border": "1px solid #333"}
    }

    # Layer 0: Satellite Background (Public Esri Tiles)
    satellite_layer = pdk.Layer(
        "TileLayer",
        data="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
        tile_size=256,
        pickable=False
    )

    r = pdk.Deck(
        layers=[satellite_layer, hexagon_layer, column_layer],
        initial_view_state=view_state,
        tooltip=tooltip,
        map_style=None, # 커스텀 타일을 사용하므로 기본 스타일 비활성화
    )
    
    r.to_html(map_file)
    print(f"Enhanced 3D Multi-Layer Map generated at {map_file}")

if __name__ == "__main__":
    main()

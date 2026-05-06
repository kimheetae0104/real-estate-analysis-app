import os
import json
import pickle
import pandas as pd
import numpy as np
import pydeck as pdk
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm

RAW_DIR = ".tmp/raw"
MODELS_DIR = ".tmp/models"
RESULTS_DIR = ".tmp/results"


def set_korean_font():
    candidates = [
        "/System/Library/Fonts/Supplemental/AppleGothic.ttf",
        "/Library/Fonts/NanumGothic.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            fm.fontManager.addfont(path)
            plt.rcParams["font.family"] = fm.FontProperties(fname=path).get_name()
            break
    plt.rcParams["axes.unicode_minus"] = False


def load_model_and_features():
    model_path = os.path.join(MODELS_DIR, "xgb_model.pkl")
    feat_path = os.path.join(MODELS_DIR, "feature_cols.json")

    if not os.path.exists(model_path):
        raise FileNotFoundError(f"모델 파일 없음: {model_path}. 3_model_training.py를 먼저 실행하세요.")

    with open(model_path, "rb") as f:
        saved = pickle.load(f)

    # 이전 버전 호환 (dict가 아닌 모델 객체 직접 저장된 경우)
    if isinstance(saved, dict):
        model = saved["model"]
        feature_cols = saved.get("feature_cols", [])
    else:
        model = saved
        feature_cols = []

    if not feature_cols and os.path.exists(feat_path):
        with open(feat_path) as f:
            feature_cols = json.load(f)

    return model, feature_cols


def get_color_by_gap(gap_pct: float) -> list:
    """잔차 비율(%)에 따라 색상 결정"""
    if gap_pct > 30:
        return [255, 20, 100, 220]   # 강력 저평가 — 마젠타
    elif gap_pct > 10:
        return [255, 140, 0, 190]    # 저평가 — 주황
    elif gap_pct > -10:
        return [100, 200, 100, 150]  # 적정 — 초록
    else:
        return [50, 120, 255, 150]   # 고평가 — 파랑


def build_3d_map(df: pd.DataFrame, out_path: str):
    """잔차 기반 3D 시각화 맵 생성"""
    df = df.dropna(subset=["grid_lat", "grid_lon"])
    if df.empty:
        print("  경고: 좌표 데이터가 없어 지도를 생성할 수 없습니다.")
        return

    df["color"] = df["gap_pct"].apply(get_color_by_gap)
    df["elevation"] = df["predicted_value"].clip(lower=0) / 100_000  # 스케일 조정

    center_lat = df["grid_lat"].mean()
    center_lon = df["grid_lon"].mean()

    view_state = pdk.ViewState(
        latitude=center_lat,
        longitude=center_lon,
        zoom=12,
        pitch=45,
        bearing=-10,
    )

    column_layer = pdk.Layer(
        "ColumnLayer",
        df,
        get_position=["grid_lon", "grid_lat"],
        get_elevation="elevation",
        elevation_scale=3,
        radius=100,
        get_fill_color="color",
        pickable=True,
        auto_highlight=True,
    )

    scatter_layer = pdk.Layer(
        "ScatterplotLayer",
        df[df["gap_pct"] > 20],  # 저평가 지역만 강조
        get_position=["grid_lon", "grid_lat"],
        get_radius=150,
        get_fill_color=[255, 20, 100, 120],
        pickable=False,
    )

    tooltip = {
        "html": """
            <div style='font-family:sans-serif;padding:8px;min-width:200px;'>
              <b style='color:#FF0064;font-size:13px;'>📍 상권 분석 리포트</b><br/>
              <b>지역:</b> {region}<br/>
              <b>실제 공시지가:</b> {actual_price:,.0f}원/㎡<br/>
              <b>예측 가치:</b> {predicted_value:,.0f}원/㎡<br/>
              <b style='color:#FF8C00;'>갭(저평가율):</b> {gap_pct:.1f}%<br/>
              <hr style='margin:5px 0;border-color:#333'/>
              <span style='font-size:10px;color:#aaa;'>
                🟥 30%↑ 강력저평가 &nbsp; 🟧 10%↑ 저평가<br/>
                🟩 적정 &nbsp; 🟦 고평가
              </span>
            </div>
        """,
        "style": {
            "background": "rgba(10,10,20,0.92)",
            "color": "white",
            "border": "1px solid #444",
            "border-radius": "8px",
        },
    }

    satellite_layer = pdk.Layer(
        "TileLayer",
        data="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
        tile_size=256,
        pickable=False,
    )

    deck = pdk.Deck(
        layers=[satellite_layer, column_layer, scatter_layer],
        initial_view_state=view_state,
        tooltip=tooltip,
        map_style=None,
    )
    deck.to_html(out_path)
    print(f"  지도 저장: {out_path}")


def plot_radar(df: pd.DataFrame, out_path: str):
    """지역별 브랜드 밀도 레이더 차트"""
    set_korean_font()
    brand_cols = [c for c in df.columns if c.startswith("count_")]
    if not brand_cols or "region" not in df.columns:
        return

    region_avg = df.groupby("region")[brand_cols].mean()
    if region_avg.empty:
        return

    labels = [c.replace("count_", "") for c in brand_cols]
    N = len(labels)
    angles = np.linspace(0, 2 * np.pi, N, endpoint=False).tolist()
    angles += angles[:1]

    fig, ax = plt.subplots(figsize=(9, 9), subplot_kw=dict(polar=True))
    colors = plt.cm.tab10(np.linspace(0, 1, len(region_avg)))

    for (region, row), color in zip(region_avg.iterrows(), colors):
        values = row.values.tolist()
        values += values[:1]
        ax.plot(angles, values, "o-", linewidth=2, label=region, color=color)
        ax.fill(angles, values, alpha=0.1, color=color)

    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(labels, size=9)
    ax.set_title("지역별 브랜드 밀도 레이더", size=13, y=1.08)
    ax.legend(loc="upper right", bbox_to_anchor=(1.3, 1.1), fontsize=9)
    plt.tight_layout()
    plt.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  레이더 차트 저장: {out_path}")


def main():
    print("=== [Layer 3] Analysis & Visualization ===")
    os.makedirs(RESULTS_DIR, exist_ok=True)

    # 1. 예측 결과 로드 (3단계 출력)
    preds_path = os.path.join(RESULTS_DIR, "predictions.csv")
    if not os.path.exists(preds_path):
        print(f"오류: {preds_path} 없음. 3_model_training.py를 먼저 실행하세요.")
        return

    df = pd.read_csv(preds_path)
    print(f"예측 결과 로드: {len(df)}건")

    # 좌표가 없으면 모델+원본 데이터로 재생성 시도
    if "grid_lat" not in df.columns or df["grid_lat"].isna().all():
        print("  좌표 없음 → merged_grid_data.csv에서 보완 시도...")
        grid_path = os.path.join(".tmp/processed", "merged_grid_data.csv")
        if os.path.exists(grid_path):
            grid_df = pd.read_csv(grid_path)
            if "grid_lat" in grid_df.columns:
                df = pd.merge(
                    df,
                    grid_df[["grid_id", "grid_lat", "grid_lon"]],
                    on="grid_id",
                    how="left",
                    suffixes=("", "_grid"),
                )
                if "grid_lat_grid" in df.columns:
                    df["grid_lat"] = df["grid_lat"].fillna(df["grid_lat_grid"])
                    df["grid_lon"] = df["grid_lon"].fillna(df["grid_lon_grid"])

    # 2. 3D 저평가 지도 생성
    print("\n[1/3] 3D 저평가 지도 생성 중...")
    map_path = os.path.join(RESULTS_DIR, "undervalued_3d_map.html")
    build_3d_map(df, map_path)

    # 3. 레이더 차트
    print("\n[2/3] 레이더 차트 생성 중...")
    radar_path = os.path.join(RESULTS_DIR, "radar_chart.png")
    plot_radar(df, radar_path)

    # 4. 저평가 상위 지역 요약 출력
    print("\n[3/3] 저평가 상위 지역:")
    top = df.sort_values("residual", ascending=False).head(10)
    for _, row in top.iterrows():
        region = row.get("region", "알수없음")
        gap = row.get("gap_pct", 0)
        pred = row.get("predicted_value", 0)
        actual = row.get("actual_price", 0)
        print(f"  {region:10s} | 예측: {pred:>12,.0f}원 | 실제: {actual:>12,.0f}원 | 갭: {gap:+.1f}%")

    print("\n=== 분석 & 시각화 완료 ===")


if __name__ == "__main__":
    main()

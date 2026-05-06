import os
import pickle
import pandas as pd
import numpy as np
import xgboost as xgb
import shap
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
from sklearn.model_selection import KFold, cross_val_score
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score

PROCESSED_DIR = ".tmp/processed"
MODELS_DIR = ".tmp/models"
RESULTS_DIR = ".tmp/results"

# 한글 폰트 설정 (macOS)
def set_korean_font():
    candidates = [
        "/System/Library/Fonts/Supplemental/AppleGothic.ttf",
        "/Library/Fonts/NanumGothic.ttf",
        "/usr/share/fonts/truetype/nanum/NanumGothic.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            fm.fontManager.addfont(path)
            plt.rcParams["font.family"] = fm.FontProperties(fname=path).get_name()
            break
    plt.rcParams["axes.unicode_minus"] = False


def get_feature_cols(df: pd.DataFrame) -> list[str]:
    exclude = {"grid_id", "행정구", "avg_land_price", "med_land_price", "price_count",
               "grid_lat", "grid_lon", "공시지가"}
    return [c for c in df.columns if c not in exclude and df[c].dtype in [np.float64, np.int64, float, int]]


def plot_feature_importance(model, feature_names: list[str], out_path: str):
    set_korean_font()
    importance = model.feature_importances_
    sorted_idx = np.argsort(importance)[::-1]
    top_n = min(15, len(feature_names))

    fig, ax = plt.subplots(figsize=(10, 6))
    bars = ax.barh(
        [feature_names[i].replace("count_", "") for i in sorted_idx[:top_n]][::-1],
        importance[sorted_idx[:top_n]][::-1],
        color="steelblue",
    )
    ax.set_xlabel("Feature Importance (Gain)")
    ax.set_title("브랜드별 공시지가 영향력 순위 (Feature Importance)", fontsize=13)
    for bar, val in zip(bars, importance[sorted_idx[:top_n]][::-1]):
        ax.text(bar.get_width() + 0.001, bar.get_y() + bar.get_height() / 2,
                f"{val:.4f}", va="center", fontsize=9)
    plt.tight_layout()
    plt.savefig(out_path, dpi=150)
    plt.close()


def plot_shap(model, X: pd.DataFrame, out_path: str):
    set_korean_font()
    explainer = shap.TreeExplainer(model)
    shap_values = explainer.shap_values(X)

    fig, ax = plt.subplots(figsize=(10, 6))
    shap.summary_plot(shap_values, X, show=False, plot_size=None)
    plt.title("SHAP Summary: 브랜드별 공시지가 기여도", fontsize=12)
    plt.tight_layout()
    plt.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close()


def plot_scatter(y_test, y_pred, out_path: str):
    set_korean_font()
    fig, ax = plt.subplots(figsize=(7, 7))
    ax.scatter(y_test, y_pred, alpha=0.5, s=20, color="steelblue", label="예측값")
    lim = [min(y_test.min(), y_pred.min()) * 0.9, max(y_test.max(), y_pred.max()) * 1.1]
    ax.plot(lim, lim, "r--", linewidth=1.5, label="완벽한 예측선")
    ax.set_xlabel("실제 공시지가 (원/㎡)")
    ax.set_ylabel("예측 공시지가 (원/㎡)")
    ax.set_title("실제 vs 예측 공시지가", fontsize=12)
    ax.legend()
    plt.tight_layout()
    plt.savefig(out_path, dpi=150)
    plt.close()


def main():
    print("=== [Layer 3] Model Training ===")
    os.makedirs(MODELS_DIR, exist_ok=True)
    os.makedirs(RESULTS_DIR, exist_ok=True)

    data_file = os.path.join(PROCESSED_DIR, "merged_grid_data.csv")
    if not os.path.exists(data_file):
        print(f"오류: {data_file} 없음. 2_data_preprocessing.py를 먼저 실행하세요.")
        return

    df = pd.read_csv(data_file)
    print(f"데이터 로드: {df.shape}")

    target_col = "avg_land_price" if "avg_land_price" in df.columns else "공시지가"
    feature_cols = get_feature_cols(df)

    if not feature_cols:
        print("오류: 피처 컬럼을 찾을 수 없습니다.")
        return

    X = df[feature_cols].fillna(0)
    y = df[target_col]

    print(f"피처: {feature_cols}")
    print(f"타겟: {target_col}, 샘플 수: {len(X)}")

    if len(X) < 10:
        print("경고: 샘플이 너무 적습니다. 데이터를 더 수집해주세요.")
        # 최소한의 학습을 위해 진행
        n_splits = min(3, len(X))
    else:
        n_splits = 5

    # XGBoost 모델
    model = xgb.XGBRegressor(
        objective="reg:squarederror",
        n_estimators=300,
        learning_rate=0.05,
        max_depth=4,
        subsample=0.8,
        colsample_bytree=0.8,
        min_child_weight=3,
        gamma=0.1,
        random_state=42,
        verbosity=0,
    )

    # K-Fold Cross Validation
    if len(X) >= 10:
        kf = KFold(n_splits=n_splits, shuffle=True, random_state=42)
        cv_scores = cross_val_score(model, X, y, cv=kf, scoring="r2")
        print(f"\nCV R² (평균): {cv_scores.mean():.4f} ± {cv_scores.std():.4f}")

    # 전체 데이터로 최종 학습
    model.fit(X, y)
    y_pred_all = model.predict(X)

    rmse = np.sqrt(mean_squared_error(y, y_pred_all))
    mae = mean_absolute_error(y, y_pred_all)
    r2 = r2_score(y, y_pred_all)

    metrics_path = os.path.join(RESULTS_DIR, "metrics.txt")
    with open(metrics_path, "w", encoding="utf-8") as f:
        f.write(f"RMSE: {rmse:.2f}\n")
        f.write(f"MAE: {mae:.2f}\n")
        f.write(f"R2 Score: {r2:.4f}\n")
        if len(X) >= 10:
            f.write(f"CV R² (mean): {cv_scores.mean():.4f}\n")
            f.write(f"CV R² (std): {cv_scores.std():.4f}\n")
        f.write(f"\n학습 샘플 수: {len(X)}\n")
        f.write(f"피처 수: {len(feature_cols)}\n")

    print(f"\n[모델 평가]\n  RMSE: {rmse:,.0f}원\n  MAE: {mae:,.0f}원\n  R²: {r2:.4f}")

    # 예측 결과 저장 (잔차 포함)
    result_df = df[["grid_id"]].copy() if "grid_id" in df.columns else pd.DataFrame()
    if "grid_lat" in df.columns:
        result_df["grid_lat"] = df["grid_lat"]
        result_df["grid_lon"] = df["grid_lon"]
    if "행정구" in df.columns:
        result_df["region"] = df["행정구"]
    for col in feature_cols:
        result_df[col] = X[col].values
    result_df["actual_price"] = y.values
    result_df["predicted_value"] = y_pred_all
    result_df["residual"] = y_pred_all - y.values  # 양수 = 저평가
    result_df["gap_pct"] = (result_df["residual"] / result_df["actual_price"] * 100).round(1)

    preds_path = os.path.join(RESULTS_DIR, "predictions.csv")
    result_df.to_csv(preds_path, index=False, encoding="utf-8-sig")

    # 저평가 상위 지역 추출
    top_opps = result_df.sort_values("residual", ascending=False).head(20)
    top_opps.to_csv(os.path.join(RESULTS_DIR, "top_opportunities.csv"), index=False, encoding="utf-8-sig")

    # 차트 저장
    print("\n차트 생성 중...")
    plot_feature_importance(model, feature_cols, os.path.join(RESULTS_DIR, "feature_importance.png"))
    print("  feature_importance.png 저장 완료")

    try:
        plot_shap(model, X, os.path.join(RESULTS_DIR, "shap_summary.png"))
        print("  shap_summary.png 저장 완료")
    except Exception as e:
        print(f"  SHAP 차트 생성 실패: {e}")

    plot_scatter(y, pd.Series(y_pred_all), os.path.join(RESULTS_DIR, "scatter_plot.png"))
    print("  scatter_plot.png 저장 완료")

    # 모델 저장
    model_path = os.path.join(MODELS_DIR, "xgb_model.pkl")
    with open(model_path, "wb") as f:
        pickle.dump({"model": model, "feature_cols": feature_cols}, f)
    print(f"\n모델 저장: {model_path}")

    # 피처 컬럼도 별도 저장 (4단계에서 사용)
    import json
    with open(os.path.join(MODELS_DIR, "feature_cols.json"), "w") as f:
        json.dump(feature_cols, f)

    print("\n=== 모델 학습 완료 ===")


if __name__ == "__main__":
    main()

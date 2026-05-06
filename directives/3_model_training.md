# 3. 모델 학습 및 검증 (Model Training & Validation)

## 목표 (Goal)
격자 기반 데이터셋으로 XGBoost 회귀 모델을 학습하고, SHAP 분석으로 브랜드별 영향력을 산출

## 입력 (Inputs)
- `.tmp/processed/merged_grid_data.csv`

## 실행 스크립트 (Tool)
```bash
python execution/3_model_training.py
```

## 출력 (Outputs)
- `.tmp/models/xgb_model.pkl` — `{"model": XGBRegressor, "feature_cols": [...]}` 딕셔너리로 저장
- `.tmp/models/feature_cols.json` — 피처 컬럼 목록 (4단계에서 사용)
- `.tmp/results/metrics.txt` — RMSE, MAE, R², CV R² (mean/std)
- `.tmp/results/predictions.csv` — 전체 데이터 예측값, 잔차(residual), 갭비율(gap_pct)
- `.tmp/results/top_opportunities.csv` — 잔차 상위 20개 (저평가 추천)
- `.tmp/results/feature_importance.png` — 브랜드 중요도 바 차트
- `.tmp/results/shap_summary.png` — SHAP 요약 플롯
- `.tmp/results/scatter_plot.png` — 실제 vs 예측 산점도

## 모델 파라미터 (현재 설정)
```python
n_estimators=300, learning_rate=0.05, max_depth=4,
subsample=0.8, colsample_bytree=0.8, min_child_weight=3, gamma=0.1
```

## predictions.csv 컬럼
- `actual_price`: 실제 공시지가
- `predicted_value`: 모델 예측값
- `residual`: predicted_value - actual_price (양수 = 저평가)
- `gap_pct`: residual / actual_price × 100

## pkl 호환성
- 이전 버전(모델 객체 직접 저장) 자동 감지하여 로드
- 피처 컬럼은 `feature_cols.json`에 별도 저장 (4단계에서 필요)

## 엣지 케이스
- 샘플 < 10개: CV 스킵, 전체 데이터로만 학습
- CV R²가 음수: 데이터 부족 or 동일 구에 동일 공시지가 → 더 많은 데이터 필요
- SHAP 실패 시 해당 차트만 스킵 (전체 파이프라인 계속)

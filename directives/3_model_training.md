# 3. 모델 학습 및 검증 (Model Training & Validation)

## 목표 (Goal)
전처리된 격자 기반 데이터셋을 활용하여 XGBoost (또는 LightGBM) 회귀(Regression) 모델을 학습하고 검증 지표를 산출합니다.

## 입력 (Inputs)
- `.tmp/processed/merged_grid_data.csv`

## 실행 스크립트 (Tool)
`python execution/3_model_training.py`

## 출력 (Outputs)
- `.tmp/models/xgb_model.pkl` (학습된 모델 파일)
- `.tmp/results/metrics.txt` (RMSE, MAE, R2 등 검증 지표 로깅)
- `.tmp/results/predictions.csv` (테스트 데이터에 대한 예측값 및 실제값 비교)

## 엣지 케이스 및 오류 처리
- **과적합(Overfitting)**: 데이터 크기가 작을 경우 과적합이 발생할 수 있습니다. Early Stopping 및 Cross-Validation(교차 검증)을 적용합니다.
- **Feature 개수 부족**: 타겟 브랜드가 하나도 발견되지 않은 희소(Sparse) 데이터셋의 경우 성능이 극히 낮을 수 있습니다.

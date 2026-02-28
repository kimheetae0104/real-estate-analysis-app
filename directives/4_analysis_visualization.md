# 4. 분석 및 시각화 (Analysis and Visualization)

## 목표 (Goal)
학습된 모델에서 산출된 예측 가치와 실제 공시지가를 비교하여 잔차(Residual, 갭)를 분석하고, 저평가된 우량 지역을 지도 위에 시각화합니다. 또한, 모델의 변수 중요도(Feature Importance)를 추출하여 브랜드별 가치 상승 기여도를 측정합니다.

## 입력 (Inputs)
- `.tmp/models/xgb_model.pkl` (학습된 모델)
- `.tmp/processed/merged_grid_data.csv` (또는 테스트 데이터셋)
- `.tmp/results/predictions.csv` (예측 결과)

## 실행 스크립트 (Tool)
`python execution/4_analysis_visualization.py`

## 출력 (Outputs)
- `.tmp/results/feature_importance.png` (브랜드 중요도 차트)
- `.tmp/results/undervalued_map.html` (Folium 기반 히트맵 시각화 파일)
- `.tmp/results/top_opportunities.csv` (투자/출점 추천 상권 리스트)

## 엣지 케이스 및 오류 처리
- **이상치 처리 (Outlier Handling)**: 예측 가치와 실제 가격 차이가 극단적으로 높은 경우(예: 개발 호재 미반영 지역 등)는 단순 저평가가 아닐 수 있습니다. 이를 필터링할 로직이 필요합니다.
- **Folium Map 랜더링 오류**: 데이터가 너무 많은 경우 브라우저 렌더링에 부하를 줄 수 있으므로 상위 N개만 지도에 표시합니다.

# 4. 분석 및 시각화 (Analysis & Visualization)

## 목표 (Goal)
학습된 모델의 예측값과 실제 공시지가를 비교해 저평가 지역을 PyDeck 3D 지도로 시각화

## 입력 (Inputs)
- `.tmp/results/predictions.csv` — 3단계 출력 (grid_lat/grid_lon 포함 필수)
- `.tmp/processed/merged_grid_data.csv` — grid_lat/grid_lon 보완용 (predictions에 없을 때)

## 실행 스크립트 (Tool)
```bash
python execution/4_analysis_visualization.py
```

## 출력 (Outputs)
- `.tmp/results/undervalued_3d_map.html` — PyDeck 3D 저평가 지도 (**5단계 대시보드가 이 파일을 사용**)
- `.tmp/results/radar_chart.png` — 지역별 브랜드 밀도 레이더 차트

## 색상 코딩 (gap_pct 기준)
| gap_pct | 색상 | 의미 |
|---------|------|------|
| > 30% | 🟥 마젠타 | 강력 저평가 |
| 10~30% | 🟧 주황 | 저평가 |
| -10~10% | 🟩 초록 | 적정 |
| < -10% | 🟦 파랑 | 고평가 |

## 좌표 처리
- `predictions.csv`에 `grid_lat`/`grid_lon` 없으면 `merged_grid_data.csv`에서 grid_id로 조인하여 보완
- 좌표가 전혀 없으면 지도 생성 스킵 (경고만 출력)

## 중요: 지도 파일명
- 생성 파일: `undervalued_3d_map.html`
- ~~`undervalued_map.html`은 구버전~~ → 5단계 대시보드가 두 파일명 모두 처리

## 엣지 케이스
- grid_lat/grid_lon 누락 → merged_grid_data.csv에서 자동 보완
- 좌표 없는 격자는 시각화에서 제외
- predictions.csv가 없으면 즉시 종료

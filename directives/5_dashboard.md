# 5. 시각화 대시보드 (Web UI Dashboard)

## 목표 (Goal)
학습된 파이프라인의 결과물(지도, 차트, 데이터 표)을 웹 브라우저를 통해 직관적으로 확인할 수 있도록 경량 웹 서버를 구동합니다.

## 입력 (Inputs)
- `.tmp/results/undervalued_map.html` (Folium 지도)
- `.tmp/results/feature_importance.png` (중요도 차트)
- `.tmp/results/top_opportunities.csv` (상위 지역 데이터)
- `.tmp/results/templates/index.html` (대시보드 메인 템플릿)

## 실행 스크립트 (Tool)
`python execution/5_dashboard.py`

## 출력 (Outputs)
- 로컬 웹 서버 구동 (기본 포트: 5050)
- 브라우저에서 `http://localhost:5050` 접속 시 대시보드 화면 렌더링

## 엣지 케이스 및 오류 처리
- **포트 충돌**: 기본 포트(5050)가 사용 중인 경우 다른 포트로 시도하거나 오류 메시지와 함께 서버를 종료합니다.
- **결과 파일 누락**: 이전 파이프라인 스크립트(`4_analysis_visualization.py`)가 실행되지 않아 결과물이 없는 경우, 사용자에게 안내 메시지를 표시합니다.
- **한글 깨짐**: CSV 데이터를 읽어 템플릿에 주입할 때 UTF-8 인코딩을 명확히 설정합니다.

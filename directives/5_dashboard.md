# 5. 대시보드 (Web Dashboard)

## 목표 (Goal)
파이프라인 결과(지도, 차트, 테이블)를 다크 테마 웹 대시보드로 제공하고, 버튼 클릭으로 각 파이프라인 단계를 웹에서 바로 실행

## 실행 스크립트 (Tool)
```bash
python execution/5_dashboard.py
# 포트 변경: DASHBOARD_PORT=5051 python execution/5_dashboard.py
```

## 출력 (Outputs)
- `http://localhost:5050` — 대시보드 메인
- `/map` — 3D 저평가 지도 (iframe)
- `/chart/<filename>` — 차트 이미지 서빙
- `/download/<filename>` — CSV 다운로드
- `/run/<script_name>` — 파이프라인 단계 실행 (GET, JSON 응답)

## 대시보드 구성
| 섹션 | 내용 |
|------|------|
| KPI 카드 | R², MAE, 격자 수, 저평가 추천 수 |
| 파이프라인 패널 | 각 단계 실행 버튼 + 완료 상태 + 로그 |
| 탭 뷰 | 저평가 지도 / 브랜드 영향력 / SHAP / 예측 정확도 |
| 기회 테이블 | 상위 20개 저평가 지역, gap_pct 색상 코딩, CSV 다운로드 |

## 지도 파일 처리 순서
1. `undervalued_3d_map.html` (PyDeck, 4단계 기본 출력)
2. `undervalued_map.html` (구버전 폴백)

## 파이프라인 실행 API
- 허용 스크립트: `1_data_acquisition`, `2_data_preprocessing`, `3_model_training`, `4_analysis_visualization`
- timeout: 300초 (5분)
- 응답: `{"output": "...", "error": "...", "returncode": 0}`

## 엣지 케이스
- 포트 충돌: `DASHBOARD_PORT` 환경변수로 변경
- 결과 파일 없음: 각 섹션에서 "파이프라인을 먼저 실행해주세요" 메시지 표시
- 템플릿은 `render_template_string` 사용 (파일 의존성 없음)

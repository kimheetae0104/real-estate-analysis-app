# 2. 공간 데이터 병합 및 Feature 엔지니어링

## 목표 (Goal)
위경도 좌표를 기반으로 상가 정보(브랜드)와 공시지가를 500m x 500m 격자(Grid) 단위로 묶어, 머신러닝 모델이 학습할 수 있는 하나의 통합 데이터프레임을 만듭니다.

## 입력 (Inputs)
- `.tmp/raw/store_info_sample.csv` (상가 데이터 - 위도, 경도, 상호명 포함)
- `.tmp/raw/land_price_sample.csv` (공시지가 데이터 - 위도, 경도, 공시지가 포함)

## 실행 스크립트 (Tool)
`python execution/2_data_preprocessing.py`

## 출력 (Outputs)
- `.tmp/processed/merged_grid_data.csv`
  - 컬럼 예시: `grid_id`, `count_starbucks`, `count_oliveyoung`, ..., `avg_land_price`

## 엣지 케이스 및 오류 처리
- **좌표 누락**: 원본 데이터에 위경도 좌표가 없는 행은 제거(Drop)하거나 결측치 처리를 수행합니다.
- **주요 브랜드 매칭 실패**: 텍스트(상호명)에서 특정 브랜드를 추출할 때 띄어쓰기나 영문/국문 혼용 케이스를 고려하여 정규표현식(Regex)을 사용합니다.
- **Grid 내 데이터 없음**: 특정 격자에 상가는 많지만 공시지가 데이터가 없는 경우, 행정동 평균으로 대치하거나 해당 격자를 학습 데이터에서 제외합니다.

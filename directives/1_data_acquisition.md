# 1. 데이터 파이프라인 시작: 원본 데이터 수집 및 적재

## 목표 (Goal)
소상공인시장진흥공단의 '상가(상권)정보' 원본과 국토교통부의 '표준지공시지가' 원본 데이터를 수집 또는 확인하여, 로컬 `.tmp/raw/` 경로에 적재합니다.

## 입력 (Inputs)
- `.env` 파일에 정의된 변수 (존재할 경우)
- (수동 다운로드의 경우) 사용자가 포털에서 다운로드한 CSV 파일들

## 실행 스크립트 (Tool)
`python execution/1_data_acquisition.py`

## 출력 (Outputs)
- `.tmp/raw/store_info_sample.csv` (상가정보 데이터)
- `.tmp/raw/land_price_sample.csv` (공시지가 데이터)

## 엣지 케이스 및 오류 처리
- **파일 없음 (FileNotFoundError)**: 스크립트가 로컬에 지정된 경로에서 파일을 찾지 못하면 오류 로그를 남깁니다. 사용자가 파일을 직접 다운로드해서 `.tmp/raw/`에 넣도록 안내합니다.
- **인코딩 문제 (UnicodeDecodeError)**: 공공데이터는 `cp949` 또는 `euc-kr` 인코딩인 경우가 많습니다. 스크립트 내에서 `utf-8`뿐만 아니라 `cp949` 처리도 지원해야 합니다.

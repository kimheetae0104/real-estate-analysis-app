# 1. 데이터 수집 (Data Acquisition)

## 목표 (Goal)
- 국토교통부(MOLIT) API에서 아파트·비주거용 실거래가 수집
- 소상공인시장진흥공단 API에서 상가(브랜드) 위치 정보 수집
- 결과물을 `.tmp/raw/`에 저장

## 입력 (Inputs)
- `.env` 파일: `MOLIT_SERVICE_KEY`, `SBIZ_SERVICE_KEY`
- 분석 대상 지역 코드: `TARGET_DISTRICTS` (스크립트 내 딕셔너리로 관리)

## 실행 스크립트 (Tool)
```bash
python execution/1_data_acquisition.py
```

## 출력 (Outputs)
- `.tmp/raw/apt_trade_raw.csv` — 아파트 실거래 (다중 구)
- `.tmp/raw/nrg_trade_raw.csv` — 비주거용 상가 실거래 (다중 구)
- `.tmp/raw/store_info_raw.csv` — 소상공인 상가정보 (브랜드 위치, SBIZ API 성공 시)

## API 명세
| API | URL | 주요 파라미터 |
|-----|-----|-------------|
| 아파트 실거래 | `http://apis.data.go.kr/1613000/RTMSDataSvcAptTrade/getRTMSDataSvcAptTrade` | LAWD_CD, DEAL_YMD |
| 비주거용 실거래 | `http://apis.data.go.kr/1613000/RTMSDataSvcNrgTrade/getRTMSDataSvcNrgTrade` | LAWD_CD, DEAL_YMD |
| 소상공인 상가정보 | `http://apis.data.go.kr/B553077/api/open/sdsc2/storeListInDong` | divId=adongCd, key=행정동코드 |

## MOLIT nrg_trade_raw 주요 컬럼
- `sggNm`: 시군구명 (예: 종로구) ← 2단계에서 행정구 매핑에 사용. **district 컬럼 없음**
- `umdNm`: 읍면동명
- `dealAmount`: 거래금액 (만원, 쉼표 포함 문자열 → 전처리 필요)
- `buildingAr`: 건물면적 (㎡)

## 폴백 전략 (데이터 없을 때)
1. 소상공인 API 실패 → `.tmp/raw/store_info_sample.csv` 사용
2. 공시지가 데이터 없음 → `.tmp/raw/land_price_sample.csv` 사용

## 중요: 지역 커버리지 주의
- `nrg_trade_raw.csv`는 `TARGET_DISTRICTS`에 지정된 구만 포함
- `store_info_sample.csv`와 `land_price_sample.csv`는 강남구·금천구 위주 샘플
- **두 데이터셋의 구(district)가 일치해야 2단계 격자 매칭이 가능**
- 불일치 시 2단계에서 구 수준 평균으로 자동 폴백

## 엣지 케이스
- API 키 미설정: 즉시 종료 및 안내 메시지 출력
- 페이지네이션: numOfRows=1000으로 전체 수집 (while loop)
- 인코딩: 저장 시 항상 `utf-8-sig` 사용

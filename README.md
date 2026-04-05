# FogPredict

한국투자증권(KIS) Open API 기반 주식 자동매매 시스템

## 기능

- **시세 데이터 수집**: 일봉/분봉 OHLCV 데이터 수집 및 SQLite 저장
- **매매 전략**: 이동평균 교차(MA Cross), RSI, 복합 전략 지원
- **자동 주문 실행**: 시장가/지정가 매수·매도, 주문 취소
- **실시간 시세**: KIS WebSocket을 통한 실시간 체결가/호가 스트리밍
- **대시보드**: Streamlit 기반 포트폴리오·P&L·거래내역 모니터링
- **리스크 관리**: 포지션 한도, 일일 손실 한도, 최대 주문 수 제한

## 설치

```bash
pip install -e ".[dev]"
```

## 설정

1. `.env.example`을 `.env`로 복사:
```bash
cp .env.example .env
```

2. KIS Open API 키 입력:
```
KIS_APP_KEY=your_app_key
KIS_APP_SECRET=your_app_secret
KIS_ACCOUNT_NO=12345678-01
KIS_IS_PAPER=true
```

3. 전략 파라미터: `config/strategies.yaml`

## 사용법

```bash
# DB 초기화
fogpredict init

# 과거 데이터 수집 (기본 60일)
fogpredict backfill --days 60

# 자동매매 시작 (기본: 모의투자)
fogpredict run

# 대시보드 실행
fogpredict dashboard
```

## 프로젝트 구조

```
src/fogpredict/
├── kis/          # KIS API 연동 (auth, REST, WebSocket)
├── data/         # 데이터 수집 및 저장 (SQLite)
├── strategy/     # 매매 전략 (MA Cross, RSI, Composite)
├── trading/      # 매매 엔진, 주문 관리, 리스크 관리
├── scheduler/    # APScheduler 작업 정의
├── dashboard/    # Streamlit 대시보드
└── utils/        # 로깅, 시간 유틸
```

## 테스트

```bash
pytest
```

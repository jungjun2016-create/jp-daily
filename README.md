# Japan Market Daily — 도쿄증시 신고가·신저가 & 섹터 이슈

**사이트: https://jungjun2016-create.github.io/jp-daily/**

평일 도쿄 마감(15:30) 40분 뒤 자동으로 갱신되는 데일리 체크 페이지. 구조는 [us-daily](https://github.com/jungjun2016-create/us-daily)와 같다.

| 영역 | 내용 |
|---|---|
| 신고가·신저가 | 도쿄증권거래소(프라임·스탠다드·그로스) 시총 1,500억엔(≈$1B)+ 보통주 중 52주 / 60일 신고가·신저가. 종목명(주요 종목은 한글)·일본어명·시가총액(억원)·PER·FW PER·배당수익률·등락률·60일 추이 |
| 종목 상세(클릭) | 비즈니스 모델(Claude 한글 번역), 연간·분기 손익(YoY·마진), 자산·부채·자본·순차입금. 株探·IR BANK·Yahoo!ファイナンス 바로가기 |
| 섹터 이슈 | TOPIX-17 업종 ETF 등 테마 ETF 수익률, 테마별 신고/신저가 분포, 급등락 종목, NHK·Nikkei Asia·Bloomberg·Google News(일본어) 헤드라인(Claude 한글 번역), Reddit. `ANTHROPIC_API_KEY`가 있으면 Claude가 일본어·영어 웹검색으로 강세·약세 이유를 출처와 함께 정리 |

## 자동 갱신 구조
GitHub Actions의 `schedule`(cron)은 몇 시간씩 늦게 도는 일이 잦아서

1. **정시 실행 = 외부 스케줄러(cron-job.org) → `workflow_dispatch` API 호출** — 평일 **16:10** KST (예비 16:40)
2. **예비 = GitHub cron** 16:23 / 17:13 / 다음 날 07:13 KST
3. `guard.py`가 "가장 최근 마감 세션을 이미 정상 빌드"했으면 건너뛴다 → 몇 번 호출돼도 세션당 한 번만 돈다. 일본 공휴일에는 그날 15:45 JST 이후 한 번만 돈다
4. 빌드 결과는 **Pages에 바로 배포**(actions/deploy-pages)

### 외부 스케줄러 설정 (cron-job.org)
- URL: `https://api.github.com/repos/jungjun2016-create/jp-daily/actions/workflows/jp-daily.yml/dispatches`
- Schedule: 매일 **16:10**, 시간대 **Asia/Seoul** (예비로 16:40 작업 하나 더)
- Request method **POST**, body `{"ref":"main"}`
- Headers: `Accept: application/vnd.github+json` · `Authorization: Bearer <토큰>` · `X-GitHub-Api-Version: 2022-11-28` · `Content-Type: application/json`
- 토큰은 us-daily용 Fine-grained token의 Repository access에 `jp-daily`를 추가해 그대로 써도 된다(권한: Actions Read and write)

## 설정값
| 종류 | 이름 | 설명 |
|---|---|---|
| Secret | `ANTHROPIC_API_KEY` | (선택) Claude 섹터 요약·BM 번역·헤드라인 번역. 없으면 자동 집계 모드 |
| Variable | `MIN_MCAP_JPY` | 유니버스 시총 하한, 엔 (기본 `150000000000` = 1,500억엔) |

## 수동 실행
Actions → `JP Daily 빌드` → **Run workflow** (`force` 체크 = 이미 갱신됐어도 다시, `force_details` = 재무 캐시 전체 재수집)

## 데이터 소스와 폴백
- 유니버스·당일 시세: TradingView 스캐너(japan) → (실패 시) 캐시 유니버스 + Yahoo quote(`7203.T`)
- 52주/60일 판정: 일봉 캐시 기준(직전 245 / 59거래일). 이력이 없으면 TradingView 52주·3개월 고저로 근사(「근사」 표시)
- 지수: Yahoo(^N225 등) → 일본거래소(JPX) 공시값(TOPIX) → TradingView
- 밸류에이션: PER(TTM) TradingView→Yahoo, FW PER Yahoo 애널리스트 컨센서스→TradingView, 배당수익률 TradingView→Yahoo
- 재무: Yahoo Finance(연간 최근 4~5년·분기 최근 5~6개). **2단계**: EDINET API 키로 유가증권보고서 XBRL(2020년~ 연간·사업부문) 보강 예정
- 어느 단계가 실패해도 가능한 데이터로 페이지를 만들고, 상단 배너와 하단 「데이터 상태」에 표시

## 구성 (웹 업로드가 쉽도록 모든 파일을 최상위에 둔 평면 구조)
| 경로 | 역할 |
|---|---|
| `build.py` | 전체 빌드 오케스트레이션 → `data/`, `_site/` |
| `market.py` | 세션 달력(JST)·지수·유니버스·일봉 캐시·신고/신저가·밸류에이션·ETF |
| `fin.py` | Yahoo 손익/재무상태 |
| `news.py` | RSS·Google News(일본어)·Yahoo·Reddit 수집과 종목/테마 매칭(일본어 회사명·`<7203>` 코드 표기) |
| `llm.py` | (선택) Anthropic API — 섹터 브리핑, BM 번역, 헤드라인 번역 |
| `themes.py` | 테마 분류 규칙·대표 ETF·주요 종목 한글명/일본어 약칭 |
| `net.py` | HTTP·Yahoo·TradingView·stooq·JPX 클라이언트 |
| `guard.py` | 세션당 중복 실행 방지 |
| `index.html`, `app.js` | 페이지 |
| `jp-daily.yml` | 워크플로 — 반드시 `.github/workflows/jp-daily.yml` 경로에 올릴 것 |
| `data/co/*.json` | 기업 상세 캐시(봇이 생성) |
| `data/archive/*.json` | 세션별 리포트 보관(봇이 생성, 페이지 상단 드롭다운) |

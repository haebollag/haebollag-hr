# 해볼락 인사 앱 — v0.2 · `https://hr.haebollag.com` (실서비스)

해볼락(지역청년문화 사회적협동조합) 인사 관리 앱 **v0.2**입니다. 2026-12-29 **실서비스(PROD)로 전환**했습니다.
화면은 그대로 4탭(요약 · 직원·계약 · 급여·4대보험 · 퇴직금)이고, 이제 **`2027년_해볼락_인사원장`(Google Sheets)** 을 읽고 씁니다.
실제 직원·근로계약서 데이터는 **원장 시트에만** 있고, 저장소에는 실데이터가 0바이트입니다.

## 구조

```
브라우저 (https://hr.haebollag.com)
  → Cloudflare Access (Google 로그인 · @haebollag.com / haebollag@gmail.com)
  → Cloudflare Pages `haebollag-hr`  (정적 PWA + Advanced Mode `_worker.js`)
      └ `/api`  Cloudflare Pages Function — Access JWT 검증 → 요청마다 HMAC-SHA256 봉투 서명
  → Apps Script 웹 앱 `해볼락 인사 API` (admin@haebollag.com 소유 · 나로 실행 · Anyone)
      └ 2027년_해볼락_인사원장 (6탭: 직원 · 근로계약서 · 급여대장 · 보험요율 · 연차메모 · 설정)
```

- 보안 봉투(내부결재·재고·재무와 동일): `{ ts, email, nonce, sig, data }` · `sig = base64(HMAC-SHA256(PROXY_SECRET, ts\nemail\nnonce\ndata))` · ±300초 · nonce 1회 · `Utilities.Charset.UTF_8` 명시 · 쓰기 `LockService`.
- 권한: 설정 탭 `adminEmails` = 백승열(himiki@)·이산하(sanha432@) 2명 (HR-SPEC §2.1: 조회·편집 모두 관리자만). 설정 탭에 `viewerEmails` 를 추가하면 그 계정에도 열람만 열린다. 근로계약서 상태 확정은 설정 탭 `contractAdminEmails`(기본 백승열).
- 쓰기 API 는 두 곳만: `createContract` · `updateContract` (근로계약서 탭 — 계약서 ID `c#` 채번, 직원당 유효본 최대 1건), `createLeaveMemo` (연차메모 탭 — `m#` 채번, 60자). 직원·급여대장·보험요율·설정 탭은 읽기만 하고 원장 시트에서 직접 입력한다.

## 4탭

| 탭 | 내용 |
|---|---|
| `요약` | 재직 인원 · 이번 달 예상 급여(급여대장 또는 직원 월급 합계) · 4대 보험 합계 · 퇴직금 적립 추정 · 계약 만료/계약서 미확정/근속 주년 알림 |
| `직원·계약` | 직원 목록 · 근로계약서(유효본/과거·참고용/미확정, `✍ 사용자가 직접 첨부·확정` 배지) · 상태 필터 · 유효본 확정 · 계약서 자리 추가 · 연차·휴가 간이 메모 |
| `급여·4대보험` | 월별 급여 대장(원장 급여대장 탭) · 4대 보험 근로자/사업주 분리 표(보험요율 탭) · 원천세 · 실수령액 |
| `퇴직금` | 퇴직금 계산기(입사일·퇴사(예정)일·월급/최근 3개월 총액) · 직원별 추계(오늘 기준) |

**빈 시트 안내**: 원장이 비어 있으면(직원 0명) 각 탭에 "2027년_해볼락_인사원장 → ○○ 탭에 입력하시면 여기에 표시돼요" 안내가 깔끔하게 나옵니다. 보험요율 탭에 해당 연도 요율이 없으면 2026 샘플 요율로 계산 중이라고 표시합니다.

## 파일

| 파일 | 내용 |
|---|---|
| `index.html` | PWA v0.2 (단일 HTML · 4탭 · `/api` 실서비스 모드 · 오류/FORBIDDEN 게이트) |
| `manifest.json` · `sw.js` | PWA 매니페스트 · 네트워크 우선 서비스워커(캐시 `haebollag-hr-v2`, `/api` POST 는 가로채지 않음) |
| `_worker.js` · `_routes.json` | Cloudflare Pages Advanced Mode Worker (`/api`,`/api/*` → Pages Function) · `cloudflare/proxy-function.js` 에서 `cloudflare/build_worker.py` 로 생성 |
| `cloudflare/proxy-function.js` · `cloudflare/build_worker.py` | `/api` 프록시 소스(Access JWT 검증 + HMAC 봉투) · `_worker.js` 생성 스크립트 |
| `_headers` | Cloudflare Pages 보안 헤더(CSP·HSTS·nosniff·no-cache) |
| `.github/workflows/deploy-cloudflare-pages.yml` | `main` 푸시 시 Cloudflare Pages 자동배포 (`wrangler pages deploy dist --project-name=haebollag-hr`) — `_worker.js`·`_routes.json`·`_headers` 포함 |
| `test/test_live_mock.py` | 로컬 Playwright 검증 (**72 PASS / 0 FAIL**) — `/api` route 모의로 빈 시트·데이터·FORBIDDEN·권한·계약 확정/추가·메모 저장 확인 · `test/run_live_mock.log` |
| `test/test_hr_gs_smoke.py` (로컬 전용 · gitignore) | Apps Script `gas/Code.gs` 순수 함수 스모크 (**102 PASS / 0 FAIL**) · `test/run_smoke_hr.log` |
| `gas/` (로컬 전용 · gitignore) | Apps Script 백엔드 `Code.gs`·`appsscript.json` (관리자 이메일 포함 — 공개 저장소에 올리지 않음) |
| `HR-SPEC.md` (로컬 전용 · gitignore) | 1단계 설계서 v0.1 |

## 검증 실행

```bash
cd /workspace/haebollag-hr
LD_LIBRARY_PATH=/workspace/.local/sysroot/usr/lib/x86_64-linux-gnu python3 test/test_live_mock.py   # 72 PASS / 0 FAIL
LD_LIBRARY_PATH=/workspace/.local/sysroot/usr/lib/x86_64-linux-gnu python3 test/test_hr_gs_smoke.py # 102 PASS / 0 FAIL
```

## 배포 구조 (2026-12-29 실서비스 전환)

- **도메인**: `hr.haebollag.com` → Cloudflare `CNAME haebollag-hr.pages.dev` (proxied) · Cloudflare Access 앱 `해볼락 인사` + `해볼락 인사 · pages.dev (우회 차단)`
- **호스팅**: Cloudflare Pages `haebollag-hr` (GitHub `haebollag/haebollag-hr` `main` 푸시 → GitHub Actions `Deploy to Cloudflare Pages`)
- **환경변수**(Pages secret_text 4개): `GAS_ENDPOINT` · `PROXY_SECRET` · `ACCESS_AUD` · `ACCESS_TEAM_DOMAIN`
- **백엔드**: Apps Script `해볼락 인사 API` (admin@haebollag.com) · 스크립트 속성 `TEST_MODE=false` · `SPREADSHEET_ID=1Q90clhAxQ9WzGjM1ONqw3kkokqJkMhxDnL0GtYYc8Xw` · `PROXY_SECRET` · `MAX_CLOCK_SKEW_SEC=300`
- **원장**: `2027년_해볼락_인사원장` (`해볼락 사내 시스템 / 인사`) — 직원·근로계약서·급여대장·보험요율·연차메모·설정 6탭
- 이전 GitHub Pages 호스팅(`CNAME`·`.nojekyll`)은 제거.

## API 요약 (`POST /api` · `{ action, payload }`)

| action | 권한 | 내용 |
|---|---|---|
| `me` | 열람 | 로그인 계정·이름·isAdmin·canConfirmContract·mode(PROD/TEST)·year·serverTime |
| `getAll` | 열람 | 직원·근로계약서·급여대장·보험요율·연차메모 + counts + canConfirmContract |
| `listEmployees` / `listContracts` / `listPayroll` / `listRates` / `listLeaves` | 열람 | 탭별 목록 |
| `createContract` | 관리자 (유효본·과거 지정은 계약서 확정 권한) | 근로계약서 자리 추가 (`empId`, `name`, `status`, `signedDate`, `periodStart`, `periodEnd`, `note`, `fileId`, `fileLink`) |
| `updateContract` | 관리자 (상태 변경은 계약서 확정 권한) | 계약서 수정·상태 확정 (유효본 중복 시 VALIDATION) |
| `createLeaveMemo` | 관리자 | 연차·휴가 메모 추가 (`text` ≤60자, `empId` 선택) |

읽기 전용 확인: `GET https://hr.haebollag.com/api` → 405 JSON · 인증 없이 → Cloudflare Access 로그인으로 302.

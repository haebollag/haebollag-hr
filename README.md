# 해볼락 인사 앱 — v0.1 · `https://hr.haebollag.com` (샘플 체험 모드)

해볼락(지역청년문화 사회적협동조합) 인사 관리 앱 **v0.1**입니다. 2026-12-27 **`https://hr.haebollag.com`** PWA로 라이브 배포했습니다(GitHub Pages).
**샘플 체험 모드** — 모든 이름·급여·계약서·보험료는 **가상 샘플**이고, 실제 직원 정보·근로계약서 연동은 **실데이터 미연결** 상태입니다.
**실제 직원 정보 0건 · 근로계약서 0건 · Google Drive 수정 0건.**

## 4탭 (모바일 390×844)

| 탭 | 내용 |
|---|---|
| `요약` | 재직 인원 · 이번 달 예상 급여 · 4대 보험 합계 · 퇴직금 적립 추정 · 근속/계약 알림 카드 |
| `직원·계약` | 가상 샘플 직원 4명 · 근로계약서 8건(`유효본`/`과거·참고용`/`미확정`, `✍ 사용자가 직접 첨부·확정` 배지) · 연차·휴가 간이 메모 |
| `급여·4대보험` | 월별 급여 대장 · 4대 보험 근로자/사업주 분리 표 · 원천세 · 실수령액 |
| `퇴직금` | **퇴직금 계산기**(입사일·퇴사(예정)일·월급/최근 3개월 총액 → 근속일수 · 1년 이상 여부 · 예상 퇴직금) · 직원별 추계 |

## 파일

| 파일 | 내용 |
|---|---|
| `HR-SPEC.md` | 1단계 설계서 v0.1 (내부 문서 · `.gitignore`로 공개 저장소 제외 — Drive 위치·보안 구조·2단계 체크리스트) |
| `index.html` | PWA v0.1 (단일 HTML · 외부 리소스 0 · 모바일 390×844 / PC 1280×800 · 다크 모드 토큰) |
| `manifest.json` · `sw.js` · `.nojekyll` | PWA 매니페스트 · 네트워크 우선 서비스워커 · GitHub Pages Jekyll 비활성화 |
| `staticwebapp.config.json` · `CNAME` | Azure Static Web Apps용 CSP/보안 헤더 설정(현재 호스팅엔 미사용·참고용) · GitHub Pages 사용자 지정 도메인 `hr.haebollag.com` |
| `icon-192.png` · `icon-512.png` · `icon-maskable-512.png` · `apple-touch-icon.png` · `favicon.ico` · `favicon-16.png` · `favicon-32.png` | PWA·파비콘 아이콘 7종 (`make_icons.py`로 Pillow 직접 렌더링) |
| `preview/live_hr_mobile.png` | **라이브** 390×844 · 요약 (hr.haebollag.com) |
| `preview/live_hr_severance.png` | **라이브** 390×844 · 퇴직금 계산기 |
| `preview/hr_mobile_summary.png` · `hr_mobile_contract.png` · `hr_mobile_severance.png` | 로컬 검증 390×844 · 요약·직원·계약·퇴직금 |
| `preview/pwa_install_ios_390x844.png` · `pwa_install_android_390x844.png` | 홈 화면에 추가 2컷 안내 (iOS Safari · Android Chrome) |
| `test/test_proto.py` | 로컬 Playwright 검증 (**226 PASS / 0 FAIL**) · `test/run.log` |
| `test/verify_live.py` | 라이브 검증 (**75 PASS / 0 FAIL**) — `https://hr.haebollag.com` HTTP 200·TLS·PWA·4탭·퇴직금 계산기·스크린샷 · `test/live.log` |
| `make_icons.py` | 아이콘 7종 생성 스크립트 (Pillow) |

## 배포 구조 (2026-12-27)

- **라이브**: `https://hr.haebollag.com` (HTTPS 200 · GitHub Pages + Let's Encrypt 자동 인증서 · Enforce HTTPS)
- **GitHub**: `https://github.com/haebollag/haebollag-hr` (`main`) — 정적 UI만, 직원 정보·근로계약서 0바이트
- **호스팅**: **GitHub Pages** (branch `main` / root, `.nojekyll`) — Azure Free SWA 10/10 한도 초과로 `finance.haebollag.com`과 같은 구조. `main`에 푸시하면 자동 재배포.
  - GitHub Pages는 응답 헤더 사용자 지정 불가 → CSP·referrer는 `index.html` `<meta>`로 적용, 서버 헤더(nosniff·X-Frame-Options·HSTS)와 `cache-control: no-store`는 없음(기본 `max-age=600`). `staticwebapp.config.json`은 Azure용 참고 파일로 유지.
- **DNS**: Squarespace `haebollag.com` → **`CNAME hr → haebollag.github.io` 1건만 추가** (기존 `www`·`monday`·`stock`·`work`·`approval`·`finance`·apex·MX·SPF·DKIM 불변)
- **`work.haebollag.com`**: `인사` 카드가 `준비 중`에서 이 라이브 링크로 연결됨 (준비 중 카드 0개)

## 로컬에서 보기

```bash
cd /workspace/haebollag-hr
python3 -m http.server 8217
# 브라우저: http://127.0.0.1:8217/index.html
```

## 검증 실행

```bash
cd /workspace/haebollag-hr
LD_LIBRARY_PATH=/workspace/.local/sysroot/usr/lib/x86_64-linux-gnu python3 test/test_proto.py   # 로컬 226 PASS / 0 FAIL
LD_LIBRARY_PATH=/workspace/.local/sysroot/usr/lib/x86_64-linux-gnu python3 test/verify_live.py   # 라이브 75 PASS / 0 FAIL
```

## 검증 결과 (2026-12-27)

- 로컬 `test/test_proto.py` → **226 PASS / 0 FAIL** (`test/run.log`) — 390×844·1280×800 가로 넘침 0px · 콘솔/페이지 오류 0 · 외부 네트워크 요청 0 · 4탭·퇴직금 계산기·PWA·홈 화면에 추가 2컷 안내
- 라이브 `test/verify_live.py` → **75 PASS / 0 FAIL** (`test/live.log`) — HTTPS 200 · TLS CN=hr.haebollag.com (Let's Encrypt, ~2027-03-27) · `http://` **301 → https://** · 라이브 파일 sha256 = 로컬 일치 · SW 제어·캐시 `haebollag-hr-v1` · 4탭·퇴직금 계산기(₩7,475,212 · 1년 미만 ₩0) · 가로 넘침 0 · 콘솔 오류 0
- 라이브 스크린샷: `preview/live_hr_mobile.png` (390×844 요약), `preview/live_hr_severance.png` (390×844 퇴직금 계산기)

## 프로토타입 요약 (전부 가상 샘플)

- **헤더**: `해볼락 인사` · `지역청년문화 사회적협동조합 · 인사 관리` · `샘플 체험 모드 · v0.1` · `관리자: 백승열 · 이산하` · `샘플 체험 모드 · 실데이터 미연결` · `‹ 업무 포털`(→ work.haebollag.com)
- **요약**: 재직 4명(정규직 2 · 기간제 2) · 이번 달 예상 급여 ₩9,200,000 · 4대 보험 합계 ₩1,946,180 · 퇴직금 적립 추정 ₩12,412,105 · 근속/계약 알림 4장
- **직원·계약**: 가상 샘플 직원 4명 · 근로계약서 자리 8건(유효본 3 / 과거·참고용 3 / 미확정 2) · 상태 필터 · 미확정 → 유효본 확정(모의) · 자리 추가(모의) · 연차·휴가 간이 메모
- **급여·4대보험**: 월별 급여 대장(2026년 12월 기본) · 4대 보험 근로자/사업주 분리 표 · 원천세 ₩1,104,477 · 실수령 합계 ₩8,095,523 · 2026 요율 안내
- **퇴직금**: 계산기 기본값(1,033일 · 1일 평균 ₩88,043 · 예상 퇴직금 ₩7,475,212) · 1년 미만 지급 대상 아님 · 경계 365일(이도현) · 프리셋 4명 · 최근 3개월 총액 모드 · 직원별 추계
- **PWA**: `manifest.json` · `sw.js`(네트워크 우선) · CSP/referrer `<meta>`(index.html head) · 아이콘 7종 · `홈 화면에 추가` 버튼 + iOS/Android 2컷 안내

## 현재 한계 · 다음 단계 (자세한 내용은 `HR-SPEC.md` §8)

- **실데이터 미연결**: 모든 값은 100% 가상 샘플입니다. 브라우저 메모리에만 있고 새로고침하면 초기 상태로 돌아갑니다(홈 화면에 추가 '다시 보지 않기' 설정만 `localStorage`에 저장).
- **관리자**: 백승열 · 이산하 (2단계에서 Google Workspace 로그인 + 2단계 인증 연동 전제)
- **2단계 전 확인 항목**: ① 근로계약서 확정본(사용자가 직접 지정) ② 실데이터 Drive 위치·권한(`himiki@` 드라이브 off) ③ 급여·4대보험 원본 양식과 갱신 주기 ④ 2027년 요율표 ⑤ 원천세 기준 ⑥ 근로자 유형·근로시간 ⑦ 로그인/SSO ⑧ 배포·도메인(완료 — `haebollag-hr` · `hr.haebollag.com`) ⑨ 근태 범위

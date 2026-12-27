#!/usr/bin/env python3
"""해볼락 인사 PWA 검증 — 로컬 HTTP 서버 + Playwright (100% 가상 샘플 · 외부 요청 0).

검증 항목:
- 헤더: ‹ 업무 포털 링크 · 관리자: 백승열 · 이산하 · 샘플 체험 모드 · 실데이터 미연결 · v0.1
- 4탭: 요약 · 직원·계약 · 급여·4대보험 · 퇴직금 전환
- 요약: 재직 4명 · 이번 달 예상 급여 ₩9,200,000 · 4대 보험 합계 ₩1,946,180 · 퇴직금 적립 추정 ₩12,412,105
        · 근속/계약 알림 4장 (D-4 · D-15 · 근로계약서 미확정 2건 · 2주년 D-10)
- 직원·계약: 가상 샘플 4명 · 근로계약서 8건 (유효본 3 / 과거·참고용 3 / 미확정 2)
        · `사용자가 직접 첨부·확정` 배지(유효본만) · 상태 필터 · 미확정 → 유효본 확정(모의) · 자리 추가(모의)
        · 연차·휴가 간이 메모(경량) 추가
- 급여·4대보험: 월별 급여 대장 4명 · 실수령 4명 · 합계 · 4대보험 근로자/사업주 분리 표(전체/개인)
        · 2026 요율 안내 · 고용보험 산출내역서 양식 안내
- 퇴직금: 계산기 기본값(1,033일 · ₩7,475,212) · 1년 미만(지급 대상 아님) · 경계 365일(이도현)
        · 프리셋 4명 · 최근 3개월 총액 모드 · 날짜/임금 오류 메시지 · 직원별 추계 4명
- 390×844 모바일 · 1280×800 PC: 가로 넘침 0px, 콘솔/페이지 오류 0, 외부 네트워크 요청 0
- PWA: manifest · 아이콘 7종(ico 포함) · 서비스워커 · 홈 화면에 추가 버튼 + iOS/Android 2컷 안내
- 스크린샷 3장: hr_mobile_summary.png · hr_mobile_contract.png · hr_mobile_severance.png
        · pwa_install_ios_390x844.png · pwa_install_android_390x844.png
"""
import os, sys, threading, functools
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright

ROOT = '/workspace/haebollag-hr'
PREVIEW = os.path.join(ROOT, 'preview')
os.makedirs(PREVIEW, exist_ok=True)
PORT = 8217
BASE = f'http://127.0.0.1:{PORT}'

TABS = ['요약', '직원·계약', '급여·4대보험', '퇴직금']
TAB_KEYS = ['summary', 'staff', 'payroll', 'severance']
SHOTS = ['hr_mobile_summary.png', 'hr_mobile_contract.png', 'hr_mobile_severance.png',
         'pwa_install_ios_390x844.png', 'pwa_install_android_390x844.png']
SAMPLE_NAMES = ['김민수(샘플)', '박지영(샘플)', '이도현(샘플)', '최하늘(샘플)']

# ---- 가상 샘플 기대값 (실제 직원·법인 금액 아님 — index.html 샘플 데이터 기준) ----
STATS = ['4명', '₩9,200,000', '₩1,946,180', '₩12,412,105']
INS_TOTAL = dict(emp='893,970', empr='1,052,210', all='1,946,180')
NET = {'e1': '₩2,350,476', 'e2': '₩2,188,297', 'e3': '₩1,945,366', 'e4': '₩1,611,384'}
TAX = dict(gross='₩9,200,000', deduct='₩1,104,477', net='₩8,095,523')
ACCRUAL = {'e1': '₩7,528,051', 'e2': '₩4,884,054', 'e3': '₩0', 'e4': '₩0'}


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


srv = ThreadingHTTPServer(('127.0.0.1', PORT), functools.partial(Quiet, directory=ROOT))
threading.Thread(target=srv.serve_forever, daemon=True).start()


class T:
    def __init__(self):
        self.p = 0
        self.f = 0
        self.fails = []

    def ok(self, cond, msg):
        if cond:
            self.p += 1
        else:
            self.f += 1
            self.fails.append(msg)
            print('  FAIL:', msg)


t = T()
console_errors = []
page_errors = []
external_reqs = []


def attach(page):
    def on_console(m):
        if m.type == 'error':
            console_errors.append(m.text)
    page.on('console', on_console)
    page.on('pageerror', lambda e: page_errors.append(str(e)))
    page.on('request', lambda r: external_reqs.append(r.url) if not r.url.startswith(BASE) and not r.url.startswith('data:') else None)


def overflow(page):
    return page.evaluate("""() => {
        const de = document.documentElement;
        const docOver = Math.max(de.scrollWidth - de.clientWidth, document.body.scrollWidth - de.clientWidth);
        const bad = [...document.querySelectorAll('body *')].filter(e => {
            const r = e.getBoundingClientRect();
            if (r.width <= 0 || r.height <= 0) return false;
            const cs = getComputedStyle(e);
            if (cs.visibility === 'hidden' || cs.display === 'none') return false;
            return r.right > window.innerWidth + 0.5 || r.left < -0.5;
        }).map(e => e.tagName + '.' + (e.className || ''));
        return { docOver, bad };
    }""")


def txt(page, sel):
    return page.locator(sel).inner_text().strip()


def num(s):
    return int(str(s).replace('−', '-').replace('₩', '').replace(',', '').replace(' ', ''))


def goto(page):
    page.goto(BASE + '/index.html', wait_until='networkidle')
    page.wait_for_function("() => document.querySelectorAll('#alertList .alert').length === 4")
    page.wait_for_timeout(120)


def check_overflow(page, label, allow=0):
    ov = overflow(page)
    t.ok(ov['docOver'] <= allow and len(ov['bad']) == 0,
         f'{label}: 가로 넘침 0px (docOver={ov["docOver"]}, bad={ov["bad"][:5]})')


def open_tab(page, key):
    page.click(f'.tab[data-tab="{key}"]')
    page.wait_for_selector(f'#view-{key}:not([hidden])')
    page.wait_for_timeout(80)


def ct_statuses(page):
    return page.eval_on_selector_all('#ctList .ct[data-ct]', """els => els.map(e => ({
        id: e.dataset.ct, status: e.dataset.status, emp: e.dataset.emp,
        file: (e.querySelector('.ct-file') || {}).textContent || '',
        badge: (e.querySelector('.badge-status') || {}).textContent || '',
        confirm: !!e.querySelector('.badge-confirm'),
        confirmText: (e.querySelector('.badge-confirm') || {}).textContent || '',
        actions: e.querySelectorAll('[data-ct-act]').length,
        hidden: e.hidden
    }))""")


def visible_ct(page):
    return page.eval_on_selector_all('#ctList .ct[data-ct]', "els => els.filter(e => !e.hidden).length")


def calc_state(page):
    return page.evaluate("""() => ({
        flag: document.getElementById('calcFlag').textContent.trim(),
        flagClass: document.getElementById('calcFlag').className,
        days: document.getElementById('calc-days').innerText.replace(/\\s+/g, ' ').trim(),
        days3: document.getElementById('calc-days3').innerText.replace(/\\s+/g, ' ').trim(),
        total3: document.getElementById('calc-total3').textContent.trim(),
        avg: document.getElementById('calc-avg').textContent.trim(),
        amount: document.getElementById('calc-amount').textContent.trim(),
        formula: document.getElementById('calc-formula').textContent.trim(),
        amountOff: document.getElementById('calcAmountBox').classList.contains('is-off'),
        err: document.getElementById('calcError').hidden ? '' : document.getElementById('calcError').textContent.trim()
    })""")


with sync_playwright() as pw:
    browser = pw.chromium.launch(headless=True)

    # =========================================================
    # 1) 모바일 390×844 — 헤더 · 4탭 · 요약
    # =========================================================
    print('== [1] 모바일 390×844 · 헤더 · 요약 ==')
    ctx = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR')
    page = ctx.new_page()
    attach(page)
    goto(page)

    t.ok('해볼락 인사' in page.title(), f'title 에 해볼락 인사 포함: {page.title()}')
    t.ok(page.locator('h1').inner_text().strip() == '해볼락 인사', 'h1 == 해볼락 인사')
    t.ok('샘플 체험 모드' in txt(page, '#protoTag') and 'v0.1' in txt(page, '#protoTag'), f'proto-tag: {txt(page, "#protoTag")}')
    t.ok(page.locator('#backLink').get_attribute('href') == 'https://work.haebollag.com', '‹ 업무 포털 링크 == https://work.haebollag.com')
    t.ok('업무 포털' in txt(page, '#backLink'), f'업무 포털 버튼 문구: {txt(page, "#backLink")}')

    admin = txt(page, '#adminBadge')
    t.ok('관리자: 백승열 · 이산하' in admin, f'관리자 배지 = 관리자: 백승열 · 이산하: {admin}')
    t.ok('Google Workspace' in (page.get_attribute('#adminBadge', 'title') or ''), '관리자 배지 title 에 Google Workspace 로그인 + 2FA 안내')
    sb = txt(page, '#sampleBadge')
    t.ok(sb == '샘플 체험 모드 · 실데이터 미연결', f'고정 배지 문구 정확: {sb}')
    note = txt(page, '#sampleNote')
    t.ok('가상 샘플' in note and '실데이터 미연결' in note and '샘플 체험 모드' in note, f'샘플 안내: {note}')

    foot = txt(page, '#foot')
    t.ok('hr.haebollag.com' in foot and 'GitHub Pages' in foot, f'footer 호스팅 계획 표기: {foot}')
    t.ok('hr.haebollag.com (GitHub Pages)' in foot and 'v0.1' in foot and '예정 · GitHub' not in foot, f'footer 라이브 주소 표기: {foot[:90]}')
    t.ok('관리자: 백승열 · 이산하' in foot, 'footer 관리자 표기')
    t.ok('샘플 체험 모드' in foot and '실데이터 미연결' in foot, 'footer 샘플 체험 모드 안내')

    # 4탭
    tab_labels = page.eval_on_selector_all('.tab', 'els => els.map(e => e.querySelector("span:last-child").textContent.trim())')
    t.ok(tab_labels == TABS, f'4탭 라벨 = {TABS}: {tab_labels}')
    tab_keys = page.eval_on_selector_all('.tab', 'els => els.map(e => e.dataset.tab)')
    t.ok(tab_keys == TAB_KEYS, f'탭 data-tab = {TAB_KEYS}: {tab_keys}')
    tabs_pos = page.evaluate("getComputedStyle(document.querySelector('.tabs')).position")
    t.ok(tabs_pos == 'fixed', f'모바일 하단 고정 탭: position={tabs_pos}')
    t.ok(page.locator('#tab-summary').get_attribute('aria-selected') == 'true', '기본 탭 = 요약')
    t.ok(page.locator('#view-summary').is_visible() and page.locator('#view-staff').is_hidden()
         and page.locator('#view-payroll').is_hidden() and page.locator('#view-severance').is_hidden(),
         '기본 화면: 요약만 보이고 나머지 3탭 숨김')

    # 요약 카드 4개
    vals = page.eval_on_selector_all('.stat-value', 'els => els.map(e => e.textContent.trim())')
    t.ok(vals == STATS, f'요약 4카드 = {STATS}: {vals}')
    sub_hc = txt(page, '#stat-headcount .stat-sub')
    t.ok('정규직 2명' in sub_hc and '기간제 2명' in sub_hc and '2026-12-27' in sub_hc, f'재직 인원 sub: {sub_hc}')
    sub_pay = txt(page, '#stat-payroll .stat-sub')
    t.ok('2026년 12월' in sub_pay and '샘플' in sub_pay, f'예상 급여 sub: {sub_pay}')
    sub_ins = txt(page, '#stat-insurance .stat-sub')
    t.ok('₩893,970' in sub_ins and '₩1,052,210' in sub_ins, f'4대 보험 sub 분리: {sub_ins}')
    sub_sev = txt(page, '#stat-severance .stat-sub')
    t.ok('1년 이상 2명' in sub_sev and '2026-12-27' in sub_sev, f'퇴직금 추정 sub: {sub_sev}')

    # 근속/계약 알림 카드
    alerts = page.eval_on_selector_all('#alertList .alert', 'els => els.map(e => e.innerText.replace(/\\s+/g, " ").trim())')
    t.ok(len(alerts) == 4, f'알림 카드 4장: {len(alerts)}')
    joined = ' | '.join(alerts)
    for needle in ['계약 만료 D-4', '최하늘(샘플)', '2026-12-31', '계약 만료 D-15', '이도현(샘플)', '2027-01-11',
                   '근로계약서 미확정 2건', '근속 2주년 D-10', '박지영(샘플)', '2027-01-06']:
        t.ok(needle in joined, f'알림에 "{needle}" 포함: {joined[:160]}')
    t.ok('D-4' in alerts[0] and 'lv-red' in page.get_attribute('#alertList .alert:nth-child(1)', 'class'), '1번 알림 = 계약 만료 D-4 (red)')

    t.ok(page.locator('.quick-links [data-goto]').count() == 3, '요약 빠른 링크 3개')
    check_overflow(page, '요약 화면')
    page.screenshot(path=os.path.join(PREVIEW, 'hr_mobile_summary.png'))
    print('  saved hr_mobile_summary.png')

    # =========================================================
    # 2) 직원·계약 탭 — 샘플 직원 4명 · 근로계약서 상태/배지/흐름 · 연차 메모
    # =========================================================
    print('== [2] 직원·계약 탭 ==')
    open_tab(page, 'staff')
    t.ok(page.locator('#tab-staff').get_attribute('aria-selected') == 'true', '직원·계약 탭 선택됨')

    emps = page.eval_on_selector_all('#empList .emp', """els => els.map(e => ({
        id: e.dataset.emp,
        name: e.querySelector('.emp-name').textContent.trim(),
        type: e.querySelector('.chip').textContent.trim(),
        ct: e.querySelector('.emp-ct').textContent.trim(),
        text: e.innerText.replace(/\\s+/g, ' ').trim()
    }))""")
    t.ok(len(emps) == 4, f'샘플 직원 4명: {len(emps)}')
    t.ok([e['name'] for e in emps] == SAMPLE_NAMES, f'직원 이름 = 가상 샘플 4명: {[e["name"] for e in emps]}')
    t.ok(all(e['name'].endswith('(샘플)') for e in emps), '모든 직원 이름에 (샘플) 표기')
    t.ok([e['type'] for e in emps].count('정규직') == 2 and [e['type'] for e in emps].count('기간제') == 2,
         f'고용형태 구성: {[e["type"] for e in emps]}')
    t.ok(all('월급' in e['text'] and '연차 잔여' in e['text'] for e in emps), '직원 카드에 월급 · 연차 잔여 표시')
    t.ok(emps[2]['ct'] == '유효본 1 · 참고 1' and emps[3]['ct'] == '미확정 2건',
         f'직원별 계약 상태 요약: {[e["ct"] for e in emps]}')
    t.ok('has-pending' in page.get_attribute('#empList .emp[data-emp="e4"] .emp-ct', 'class'), '미확정 직원 요약 배지 강조')

    # 근로계약서 영역
    cnote = txt(page, '#contractNote')
    t.ok('자동으로 판단하지 않' in cnote and '사용자가 직접 첨부·확정' in cnote and '유효본' in cnote,
         f'계약서 안내 문구: {cnote}')
    t.ok('사용자' in cnote and '직접' in cnote, '사용자 직접 첨부·확정 강조')
    t.ok(txt(page, '#contractCount') == '8건', f'계약서 건수 = 8건: {txt(page, "#contractCount")}')

    cts = ct_statuses(page)
    t.ok(len(cts) == 8, f'계약서 자리 8건: {len(cts)}')
    st_count = lambda s: sum(1 for c in cts if c['status'] == s)
    t.ok(st_count('valid') == 3 and st_count('past') == 3 and st_count('pending') == 2,
         f'상태 분포 유효본 3 / 과거·참고용 3 / 미확정 2: valid={st_count("valid")} past={st_count("past")} pending={st_count("pending")}')
    t.ok(all(c['badge'] == '유효본' for c in cts if c['status'] == 'valid'), '유효본 행 배지 = 유효본')
    t.ok(all(c['badge'] == '과거·참고용' for c in cts if c['status'] == 'past'), '과거·참고용 행 배지 = 과거·참고용')
    t.ok(all(c['badge'] == '미확정' for c in cts if c['status'] == 'pending'), '미확정 행 배지 = 미확정')
    confirm_rows = [c for c in cts if c['confirm']]
    t.ok(len(confirm_rows) == 3 and all(c['status'] == 'valid' for c in confirm_rows), '`사용자가 직접 첨부·확정` 배지는 유효본 3건에만')
    t.ok(all('사용자가 직접 첨부·확정' in c['confirmText'] for c in confirm_rows), f'확정 배지 문구: {confirm_rows[0]["confirmText"] if confirm_rows else ""}')
    t.ok(all(not c['confirm'] for c in cts if c['status'] != 'valid'), '과거·참고용·미확정 행에는 확정 배지 없음')
    t.ok(all(c['actions'] == 2 for c in cts if c['status'] == 'pending') and all(c['actions'] == 0 for c in cts if c['status'] != 'pending'),
         '미확정 행에만 확정/과거 버튼 2개')
    t.ok(all('(샘플)' in c['file'] for c in cts), '모든 계약서 파일 자리 이름에 (샘플)')

    # 상태 필터
    fchips = page.eval_on_selector_all('#ctFilter .fchip', 'els => els.map(e => ({k: e.dataset.ctfilter, t: e.textContent.trim(), p: e.getAttribute("aria-pressed")}))')
    t.ok([f['t'] for f in fchips] == ['전체 8', '유효본 3', '과거·참고용 3', '미확정 2'], f'필터 칩 라벨/건수: {[f["t"] for f in fchips]}')
    page.click('#ctFilter .fchip[data-ctfilter="pending"]')
    t.ok(visible_ct(page) == 2 and all(c['status'] == 'pending' for c in ct_statuses(page)), '필터 미확정 → 2건만')
    page.click('#ctFilter .fchip[data-ctfilter="valid"]')
    t.ok(visible_ct(page) == 3 and all(c['status'] == 'valid' for c in ct_statuses(page)), '필터 유효본 → 3건만')
    page.click('#ctFilter .fchip[data-ctfilter="past"]')
    t.ok(visible_ct(page) == 3 and all(c['status'] == 'past' for c in ct_statuses(page)), '필터 과거·참고용 → 3건만')
    page.click('#ctFilter .fchip[data-ctfilter="ALL"]')
    t.ok(visible_ct(page) == 8, '필터 전체 → 8건')
    # 목록 정렬: 확인이 필요한 미확정이 맨 위 → 유효본 → 과거·참고용
    order = [c['status'] for c in ct_statuses(page)]
    t.ok(order == ['pending', 'pending', 'valid', 'valid', 'valid', 'past', 'past', 'past'], f'계약서 정렬(미확정→유효본→과거·참고용): {order}')

    # 스크린샷: 아직 손대지 않은 초기 샘플 상태의 근로계약서 영역
    check_overflow(page, '직원·계약 화면')
    page.evaluate("document.getElementById('contractSection').scrollIntoView({block:'start'})")
    page.wait_for_timeout(150)
    page.screenshot(path=os.path.join(PREVIEW, 'hr_mobile_contract.png'))
    print('  saved hr_mobile_contract.png')
    page.evaluate("window.scrollTo(0, 0)")

    # 미확정 → 유효본 확정 (모의)
    page.click('#ctList .ct[data-ct="c7"] [data-ct-act="valid"]')
    page.wait_for_timeout(100)
    c7 = [c for c in ct_statuses(page) if c['id'] == 'c7'][0]
    t.ok(c7['status'] == 'valid' and c7['badge'] == '유효본' and c7['confirm'], 'c7 확정(모의) → 유효본 + 확정 배지')
    t.ok('모의' in txt(page, '#toast'), f'확정 후 toast 모의 안내: {txt(page, "#toast")}')
    t.ok(txt(page, '#empList .emp[data-emp="e4"] .emp-ct') == '미확정 1건', '확정 후 최하늘 계약 요약 = 미확정 1건')
    counts2 = page.eval_on_selector_all('#ctFilter .fchip', 'els => els.map(e => e.textContent.trim())')
    t.ok(counts2 == ['전체 8', '유효본 4', '과거·참고용 3', '미확정 1'], f'확정 후 필터 건수: {counts2}')
    # 이미 유효본이 있는 직원(김민수)은 미확정이 없어 다음 단계는 자리 추가로 확인

    # 계약서 자리 추가(모의) — 빈 이름 검증 → 추가
    page.click('#addContractBtn')
    page.wait_for_selector('#ctSheet:not([hidden])')
    t.ok(page.locator('#ctBackdrop').is_visible(), '계약서 시트 배경 표시')
    t.ok(page.input_value('#nc-status') == 'pending', '새 계약서 기본 상태 = 미확정')
    opts = page.eval_on_selector_all('#nc-emp option', 'els => els.map(e => e.textContent.trim())')
    t.ok(len(opts) == 4 and all('(샘플)' in o for o in opts), f'계약서 시트 직원 선택 4명(샘플): {opts}')
    page.click('#ctSubmit')
    page.wait_for_selector('#ctError:not([hidden])')
    t.ok('이름' in txt(page, '#ctError'), f'빈 이름 검증 메시지: {txt(page, "#ctError")}')
    page.fill('#nc-name', '근로계약서_최하늘(샘플)_2027-01-01.pdf')
    page.fill('#nc-note', '2027년 갱신본 · 직접 확인 후')
    page.click('#ctSubmit')
    page.wait_for_selector('#ctSheet', state='hidden')
    t.ok(txt(page, '#contractCount') == '9건', f'자리 추가 후 계약서 9건: {txt(page, "#contractCount")}')
    c9 = [c for c in ct_statuses(page) if c['status'] == 'pending' and c['emp'] == 'e4']
    t.ok(len(c9) == 2 and any('2027-01-01' in c['file'] for c in c9), f'추가한 자리 = 미확정으로 표시: {[c["file"] for c in c9]}')
    counts3 = page.eval_on_selector_all('#ctFilter .fchip', 'els => els.map(e => e.textContent.trim())')
    t.ok(counts3 == ['전체 9', '유효본 4', '과거·참고용 3', '미확정 2'], f'자리 추가 후 필터 건수: {counts3}')

    # 과거·참고용으로 (모의)
    page.click('#ctList .ct[data-ct="c8"] [data-ct-act="past"]')
    page.wait_for_timeout(80)
    c8 = [c for c in ct_statuses(page) if c['id'] == 'c8'][0]
    t.ok(c8['status'] == 'past' and c8['badge'] == '과거·참고용' and not c8['confirm'], 'c8 과거·참고용 지정(모의)')

    # 연차·휴가 간이 메모
    leaves = page.eval_on_selector_all('#leaveList li', 'els => els.map(e => e.textContent.trim())')
    t.ok(len(leaves) == 4 and '잔여 6일' in leaves[0] and '최하늘(샘플)' in leaves[3], f'연차 메모 4건: {leaves}')
    lnote = txt(page, '#leaveSection')
    t.ok('출퇴근 체크' in lnote and '경량' in lnote, '근태 = 연차·휴가 간이 메모(경량) 안내')
    page.fill('#leaveInput', '12/30 김민수(샘플) 오전 반차 예정')
    page.click('#leaveAddBtn')
    page.wait_for_timeout(80)
    leaves2 = page.eval_on_selector_all('#leaveList li', 'els => els.map(e => e.textContent.trim())')
    t.ok(len(leaves2) == 5 and '12/30 김민수(샘플) 오전 반차 예정' in leaves2[-1], f'연차 메모 추가: {leaves2[-1]}')
    t.ok(page.locator('#leaveList li').nth(4).get_attribute('class') == 'memo', '새 메모는 memo 표시')

    check_overflow(page, '직원·계약 화면 (상태 변경 후)')
    page.evaluate("window.scrollTo(0, 0)")

    # =========================================================
    # 3) 급여·4대보험 탭
    # =========================================================
    print('== [3] 급여·4대보험 탭 ==')
    open_tab(page, 'payroll')
    t.ok(page.locator('#monthSelect').input_value() == '2026-12', '기본 월 = 2026-12')
    mopts = page.eval_on_selector_all('#monthSelect option', 'els => els.map(e => e.textContent.trim())')
    t.ok(len(mopts) == 3 and '2026년 12월' in mopts[0] and '2026년 11월' in mopts[1] and '2026년 10월' in mopts[2],
         f'월 선택 옵션: {mopts}')
    t.ok('2026년 12월' in txt(page, '#payrollMonthLabel'), f'대장 월 라벨: {txt(page, "#payrollMonthLabel")}')
    t.ok(txt(page, '#payrollCount') == '4명', '급여 대장 인원 4명')

    payrows = page.eval_on_selector_all('#payList .pay-row', """els => els.map(e => ({
        emp: e.dataset.emp,
        name: e.querySelector('.pay-name').textContent.trim(),
        net: e.querySelector('.pay-net-val').textContent.trim(),
        dds: [...e.querySelectorAll('.pay-grid dd')].map(d => d.textContent.trim()),
        dts: [...e.querySelectorAll('.pay-grid dt')].map(d => d.textContent.trim())
    }))""")
    t.ok(len(payrows) == 4, '급여 대장 4명')
    t.ok({r['emp']: r['net'] for r in payrows} == NET, f'직원별 실수령액: {{r["emp"]: r["net"] for r in payrows}}')
    e1 = payrows[0]
    t.ok(e1['dts'] == ['지급액', '4대 보험(근로자)', '소득세', '지방소득세'], f'급여 행 항목: {e1["dts"]}')
    t.ok(e1['dds'] == ['₩2,700,000', '−₩262,360', '−₩79,240', '−₩7,924'], f'김민수 샘플 지급/공제: {e1["dds"]}')
    t.ok(num(e1['dds'][0]) - abs(num(e1['dds'][1])) - abs(num(e1['dds'][2])) - abs(num(e1['dds'][3])) == num(e1['net']),
         '지급 − 4대보험 − 소득세 − 지방소득세 = 실수령 (e1)')
    for r in payrows:
        g = num(r['dds'][0]); d = sum(abs(num(x)) for x in r['dds'][1:])
        t.ok(g - d == num(r['net']), f'{r["emp"]} 실수령 계산 일치: {g} − {d} = {num(r["net"])}')

    t.ok(txt(page, '#pt-gross') == TAX['gross'], f'지급 합계: {txt(page, "#pt-gross")}')
    t.ok(txt(page, '#pt-deduct') == TAX['deduct'], f'공제 합계: {txt(page, "#pt-deduct")}')
    t.ok(txt(page, '#pt-net') == TAX['net'], f'실수령 합계: {txt(page, "#pt-net")}')

    # 4대 보험 부담 분리 표
    def ins_rows(page):
        return page.eval_on_selector_all('#insTable .ins-row', """els => els.map(e => ({
            key: e.dataset.key || 'head',
            cells: [...e.children].filter(c => c.tagName === 'SPAN').map(c => c.textContent.trim())
        }))""")
    ir = ins_rows(page)
    t.ok([r['key'] for r in ir] == ['head', 'pen', 'health', 'care', 'unemp', 'ind', 'total'], f'4대보험 표 행: {[r["key"] for r in ir]}')
    t.ok(ir[0]['cells'] == ['항목', '근로자', '사업주', '합계'], f'4대보험 표 헤더: {ir[0]["cells"]}')
    t.ok([ir[1]['cells'][0], ir[2]['cells'][0], ir[3]['cells'][0], ir[4]['cells'][0], ir[5]['cells'][0]]
         == ['국민연금', '건강보험', '장기요양', '고용보험', '산재보험'], '5개 보험 이름')
    tot = ir[6]['cells']
    t.ok(tot[1:] == [INS_TOTAL['emp'], INS_TOTAL['empr'], INS_TOTAL['all']], f'전체 합계 = {tot[1:]}')
    t.ok([ir[1]['cells'][1], ir[1]['cells'][2], ir[1]['cells'][3]] == ['437,000', '437,000', '874,000'], f'전체 국민연금 행: {ir[1]["cells"]}')
    t.ok(ir[5]['cells'][1] == '—' and ir[5]['cells'][2] == '135,240', f'산재보험: 근로자 없음(—) · 사업주 135,240: {ir[5]["cells"]}')
    t.ok('전체 4명' in txt(page, '#insTable'), '전체 4명 기준 표기')

    page.select_option('#insEmp', 'e1')
    page.wait_for_timeout(100)
    ir1 = ins_rows(page)
    t.ok(ir1[6]['cells'][1:] == ['262,360', '308,800', '571,160'], f'김민수 1명 합계: {ir1[6]["cells"][1:]}')
    t.ok(ir1[1]['cells'][1:] == ['128,250', '128,250', '256,500'], f'김민수 국민연금: {ir1[1]["cells"][1:]}')
    t.ok(ir1[4]['cells'][1:] == ['24,300', '31,050', '55,350'], f'김민수 고용보험 분리: {ir1[4]["cells"][1:]}')
    t.ok(ir1[3]['cells'][1:] == ['12,750', '12,750', '25,500'], f'김민수 장기요양: {ir1[3]["cells"][1:]}')
    t.ok('김민수(샘플)' in txt(page, '#insTable'), '개인 기준 표기')
    page.select_option('#insEmp', 'ALL')
    page.wait_for_timeout(80)
    t.ok(ins_rows(page)[6]['cells'][1:] == [INS_TOTAL['emp'], INS_TOTAL['empr'], INS_TOTAL['all']], '전체로 되돌림')

    insnote = txt(page, '#insRatesNote')
    for needle in ['2026년 요율', '9.5%', '7.19%', '13.14%', '1.15%', '1.47%', '10원 미만']:
        t.ok(needle in insnote, f'요율 안내에 "{needle}" 포함: {insnote[:120]}')
    src_txt = page.locator('#insSource').text_content()
    t.ok('고용보험 산출내역서' in src_txt and '근로자 실업급여' in src_txt and '정산보험료' in src_txt and '11-4. 4대 사회보험 산출내역서' in src_txt,
         '고용보험 산출내역서 양식 안내(열 이름 구조)')
    page.click('#insSource summary')
    page.wait_for_timeout(80)

    page.select_option('#monthSelect', '2026-11')
    page.wait_for_timeout(100)
    t.ok('2026년 11월' in txt(page, '#payrollMonthLabel'), f'월 전환 라벨: {txt(page, "#payrollMonthLabel")}')
    t.ok(page.locator('#payList .pay-row').count() == 4 and txt(page, '#pt-net') == TAX['net'], '11월 대장도 샘플 동일 (4명)')
    page.select_option('#monthSelect', '2026-12')
    page.wait_for_timeout(80)

    check_overflow(page, '급여·4대보험 화면')

    # =========================================================
    # 4) 퇴직금 탭 — 계산기 인터랙션
    # =========================================================
    print('== [4] 퇴직금 탭 · 계산기 ==')
    open_tab(page, 'severance')
    t.ok(page.input_value('#calc-join') == '2024-03-04', '기본 입사일 2024-03-04')
    t.ok(page.input_value('#calc-leave') == '2026-12-31', '기본 퇴사(예정)일 2026-12-31')
    t.ok(page.input_value('#calc-wage') == '2700000', '기본 월급 2700000')
    t.ok(txt(page, '#calc-wage-label') == '월급 (세전)', '기본 임금 입력 방식 = 월급')

    c = calc_state(page)
    t.ok('지급 대상' in c['flag'] and '1년 이상' in c['flag'] and 'bad' not in c['flagClass'], f'기본값 지급 대상: {c["flag"]}')
    t.ok('1,033일' in c['days'] and '2년 9개월 27일' in c['days'], f'근속일수 1,033일 (2년 9개월 27일): {c["days"]}')
    t.ok('92일' in c['days3'] and '2026-10-01 ~ 2026-12-31' in c['days3'], f'최근 3개월 일수 92일: {c["days3"]}')
    t.ok(c['total3'] == '₩8,100,000', f'최근 3개월 임금 총액 ₩8,100,000: {c["total3"]}')
    t.ok(c['avg'] == '₩88,043', f'1일 평균임금 ₩88,043: {c["avg"]}')
    t.ok(c['amount'] == '₩7,475,212', f'예상 퇴직금 ₩7,475,212: {c["amount"]}')
    t.ok('₩88,043 × 30일 × 1,033/365' in c['formula'], f'계산식 표시: {c["formula"]}')
    t.ok(not c['amountOff'], '지급 대상이면 결과 강조')
    t.ok(c['err'] == '', '기본값 오류 없음')

    # 1년 미만 케이스
    page.fill('#calc-join', '2026-06-01')
    page.fill('#calc-wage', '2000000')
    page.wait_for_timeout(80)
    c = calc_state(page)
    t.ok('지급 대상 아님' in c['flag'] and '365일 미만' in c['flag'] and 'bad' in c['flagClass'], f'1년 미만 → 지급 대상 아님: {c["flag"]}')
    t.ok('214일' in c['days'], f'1년 미만 근속 214일: {c["days"]}')
    t.ok(c['avg'] == '₩65,217', f'1년 미만 1일 평균 ₩65,217: {c["avg"]}')
    t.ok(c['amount'] == '₩0', f'1년 미만 예상 퇴직금 ₩0: {c["amount"]}')
    t.ok(c['amountOff'], '지급 대상 아님 → 금액 상자 흐리게')
    t.ok('1년(365일) 이상' in c['formula'], f'1년 미만 안내 문구: {c["formula"]}')

    # 오류: 퇴사일 < 입사일
    page.fill('#calc-leave', '2026-01-01')
    page.wait_for_timeout(80)
    c = calc_state(page)
    t.ok('빨라요' in c['err'], f'퇴사일 < 입사일 오류: {c["err"]}')
    t.ok('입력값을 확인해 주세요' in c['flag'] and c['amount'] == '—', '오류 시 결과 비움')
    # 오류: 임금 0
    page.fill('#calc-leave', '2026-12-31')
    page.fill('#calc-wage', '0')
    page.wait_for_timeout(80)
    c = calc_state(page)
    t.ok('임금' in c['err'] and '0보다 큰' in c['err'], f'임금 0 오류: {c["err"]}')

    # 프리셋: 이도현 → 계약만료일 퇴사 시 정확히 365일(지급 대상 경계)
    page.click('#calcPresets .preset[data-preset="e3"]')
    page.wait_for_timeout(100)
    t.ok(page.input_value('#calc-join') == '2026-01-12' and page.input_value('#calc-leave') == '2027-01-11'
         and page.input_value('#calc-wage') == '2200000', '이도현 프리셋 값 채움')
    t.ok(page.get_attribute('#calcPresets .preset[data-preset="e3"]', 'aria-pressed') == 'true', '프리셋 선택 표시')
    c = calc_state(page)
    t.ok('지급 대상' in c['flag'] and 'bad' not in c['flagClass'] and '365일' in c['flag'], f'이도현 365일 = 지급 대상 경계: {c["flag"]}')
    t.ok(c['avg'] == '₩71,739' and c['amount'] == '₩2,152,170', f'이도현 계산: avg {c["avg"]} amount {c["amount"]}')

    # 프리셋: 최하늘 → 1년 미만
    page.click('#calcPresets .preset[data-preset="e4"]')
    page.wait_for_timeout(100)
    c = calc_state(page)
    t.ok(page.input_value('#calc-join') == '2026-07-01' and page.input_value('#calc-leave') == '2026-12-31', '최하늘 프리셋 날짜')
    t.ok('지급 대상 아님' in c['flag'] and '184일' in c['days'] and c['amount'] == '₩0', f'최하늘 184일 → 대상 아님: {c["flag"]} / {c["days"]}')

    # 프리셋: 박지영 → 725일
    page.click('#calcPresets .preset[data-preset="e2"]')
    page.wait_for_timeout(100)
    c = calc_state(page)
    t.ok('725일' in c['days'] and c['amount'] == '₩4,857,758', f'박지영 계산 725일 ₩4,857,758: {c["days"]} / {c["amount"]}')

    # 프리셋: 김민수 → 최근 3개월 총액 모드
    page.click('#calcPresets .preset[data-preset="e1"]')
    page.wait_for_timeout(100)
    page.click('#segbtn-lump')
    page.wait_for_timeout(100)
    t.ok(page.get_attribute('#segbtn-lump', 'aria-selected') == 'true' and page.get_attribute('#segbtn-monthly', 'aria-selected') == 'false',
         '최근 3개월 총액 모드 선택')
    t.ok(txt(page, '#calc-wage-label') == '최근 3개월 임금 총액', f'모드 라벨: {txt(page, "#calc-wage-label")}')
    t.ok(page.input_value('#calc-wage') == '8100000', f'모드 전환 시 월급×3 자동 입력: {page.input_value("#calc-wage")}')
    c = calc_state(page)
    t.ok(c['amount'] == '₩7,475,212' and c['avg'] == '₩88,043', f'총액 8,100,000 → 같은 결과: {c["amount"]}')
    page.fill('#calc-wage', '6000000')
    page.wait_for_timeout(80)
    c = calc_state(page)
    t.ok(c['avg'] == '₩65,217' and c['amount'] == '₩5,537,191', f'총액 6,000,000 → avg ₩65,217 · 퇴직금 ₩5,537,191: {c["avg"]} / {c["amount"]}')
    page.click('#segbtn-monthly')
    page.wait_for_timeout(100)
    t.ok(txt(page, '#calc-wage-label') == '월급 (세전)' and page.input_value('#calc-wage') == '2000000', f'월급 모드 전환: {page.input_value("#calc-wage")}')
    c = calc_state(page)
    t.ok(c['amount'] == '₩5,537,191', f'월급 2,000,000 → 같은 결과 유지: {c["amount"]}')

    # 안내 문구
    warn = txt(page, '#calcWarn')
    t.ok('간이 추정치' in warn and '근로계약서' in warn and '노무사' in warn and '실제 정산' in warn, f'퇴직금 경고 문구: {warn}')
    info = txt(page, '#sevInfo')
    t.ok('365일' in info and '1일 평균임금' in info and '재직일수' in info, '퇴직금 계산 메모 안내')

    # 직원별 퇴직금 추계
    acc = page.eval_on_selector_all('#accrualList .accrual', """els => els.map(e => ({
        emp: e.dataset.emp,
        amount: e.querySelector('.accrual-amount').textContent.trim(),
        chip: e.querySelector('.chip').textContent.trim(),
        note: (e.querySelector('.accrual-note') || {}).textContent || '',
        text: e.innerText.replace(/\\s+/g, ' ').trim()
    }))""")
    t.ok(len(acc) == 4, '퇴직금 추계 4명')
    t.ok({a['emp']: a['amount'] for a in acc} == ACCRUAL, f'직원별 추계액: {{a["emp"]: a["amount"] for a in acc}}')
    t.ok('대상' in acc[0]['chip'] and '대상' in acc[1]['chip'] and '대상 아님' in acc[2]['chip'] and '대상 아님' in acc[3]['chip'],
         f'추계 대상 칩: {[a["chip"] for a in acc]}')
    t.ok('2027-01-11' in acc[2]['note'] and '365일' in acc[2]['note'], f'이도현 경계 안내: {acc[2]["note"]}')
    t.ok('1,029일' in acc[0]['text'] and '721일' in acc[1]['text'] and '350일' in acc[2]['text'] and '180일' in acc[3]['text'],
         f'추계 근속일수: {[a["text"][:40] for a in acc]}')
    t.ok('2026-12-27' in txt(page, '#accrualAsOf'), f'추계 기준일 표기: {txt(page, "#accrualAsOf")}')

    check_overflow(page, '퇴직금 화면')

    # 스크린샷: 계산기 기본값(김민수 프리셋) 상태로 카드 상단을 맞춰 캡처
    page.click('#calcPresets .preset[data-preset="e1"]')
    page.wait_for_timeout(150)
    page.evaluate("document.getElementById('toast').classList.remove('show')")
    page.evaluate("document.getElementById('calcCard').scrollIntoView({block:'start'})")
    page.wait_for_timeout(150)
    page.screenshot(path=os.path.join(PREVIEW, 'hr_mobile_severance.png'))
    print('  saved hr_mobile_severance.png')
    page.evaluate("window.scrollTo(0, 0)")

    ctx.close()

    # =========================================================
    # 5) PC 1280×800 — 4탭 전환 · 가로 넘침 0
    # =========================================================
    print('== [5] PC 1280×800 ==')
    ctx = browser.new_context(viewport={'width': 1280, 'height': 800})
    page = ctx.new_page()
    attach(page)
    goto(page)
    tabs_pos = page.evaluate("getComputedStyle(document.querySelector('.tabs')).position")
    t.ok(tabs_pos != 'fixed', f'PC 에서는 탭이 하단 고정 아님: position={tabs_pos}')
    check_overflow(page, 'PC 요약')
    for key in TAB_KEYS[1:]:
        open_tab(page, key)
        check_overflow(page, f'PC {key} 화면')
    # PC 에서도 계산기 동작
    open_tab(page, 'severance')
    page.fill('#calc-join', '2026-06-01')
    page.fill('#calc-leave', '2026-12-31')
    page.fill('#calc-wage', '2000000')
    page.wait_for_timeout(100)
    t.ok(calc_state(page)['amount'] == '₩0' and '지급 대상 아님' in calc_state(page)['flag'], 'PC 계산기 1년 미만 케이스')
    ctx.close()

    # =========================================================
    # 6) PWA — manifest · 아이콘 7종 · 서비스워커 · 홈 화면에 추가 2컷 안내
    # =========================================================
    print('== [6] PWA · manifest · 아이콘 · SW · 홈 화면에 추가 ==')
    ctx = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2)
    page = ctx.new_page()
    attach(page)
    goto(page)

    head = page.eval_on_selector('head', 'e => e.innerHTML')
    t.ok('<link rel="manifest" href="/manifest.json?v=1">' in head, 'head manifest 링크')
    for href in ['/favicon.ico?v=1', '/favicon-32.png?v=1', '/favicon-16.png?v=1', '/apple-touch-icon.png?v=1']:
        t.ok(f'href="{href}"' in head, f'head 아이콘 링크 {href}')
    t.ok('name="apple-mobile-web-app-capable" content="yes"' in head, 'apple-mobile-web-app-capable')
    t.ok('name="apple-mobile-web-app-title" content="해볼락 인사"' in head, 'apple-mobile-web-app-title = 해볼락 인사')
    t.ok('href="data:,"' not in head, '옛 빈 data 파비콘 링크 제거')

    man = page.evaluate("() => fetch('/manifest.json?v=1').then(r => r.json())")
    t.ok(man.get('name') == '해볼락 인사' and man.get('short_name') == '해볼락 인사', f"manifest name: {man.get('name')} / {man.get('short_name')}")
    t.ok(man.get('display') == 'standalone' and man.get('start_url') == '/' and man.get('scope') == '/' and man.get('lang') == 'ko',
         'manifest display/start_url/scope/lang')
    t.ok(man.get('theme_color') == '#2f7d87' and man.get('background_color') == '#f6efe2', 'manifest theme/background 색')
    icons = [(i.get('src'), i.get('sizes'), i.get('purpose')) for i in man.get('icons', [])]
    t.ok(icons == [('/icon-192.png?v=1', '192x192', 'any'), ('/icon-512.png?v=1', '512x512', 'any'), ('/icon-maskable-512.png?v=1', '512x512', 'maskable')],
         f'manifest 아이콘 3종: {icons}')

    icon_specs = [('/icon-192.png', 192), ('/icon-512.png', 512), ('/icon-maskable-512.png', 512),
                  ('/apple-touch-icon.png', 180), ('/favicon-32.png', 32), ('/favicon-16.png', 16)]
    icon_dims = page.evaluate("""async (paths) => {
        const out = {};
        for (const p of paths) {
            const res = await fetch(p);
            const blob = await res.blob();
            let dims = null;
            try { const bmp = await createImageBitmap(blob); dims = [bmp.width, bmp.height]; } catch (e) {}
            out[p] = { status: res.status, type: res.headers.get('content-type'), len: blob.size, dims };
        }
        return out;
    }""", [p for p, _ in icon_specs])
    for p, size in icon_specs:
        d = icon_dims[p]
        t.ok(d['status'] == 200 and d['type'] == 'image/png' and d['len'] > 100 and d['dims'] == [size, size],
             f'아이콘 {p} 200 image/png {size}×{size}: {d}')
    ico = page.evaluate("() => fetch('/favicon.ico').then(async r => ({status: r.status, type: r.headers.get('content-type'), len: (await r.arrayBuffer()).byteLength}))")
    t.ok(ico['status'] == 200 and ico['len'] > 1000, f'favicon.ico 200: {ico}')

    # 서비스워커 등록·활성·제어 + 캐시 셸
    page.wait_for_function("() => navigator.serviceWorker && navigator.serviceWorker.ready.then(r => !!r.active)", timeout=15000)
    sw = page.evaluate("""async () => {
        const reg = await navigator.serviceWorker.ready;
        const keys = await caches.keys();
        const name = keys.find(k => k.startsWith('haebollag-hr')) || '';
        const cache = name ? await caches.open(name) : null;
        const reqs = cache ? await cache.keys() : [];
        return { scope: reg.scope, active: !!(reg.active && reg.active.state === 'activated'), keys, name,
                 cached: reqs.map(r => new URL(r.url).pathname) };
    }""")
    t.ok(sw['active'] and sw['scope'] == BASE + '/', f'서비스워커 activated · scope {BASE}/: {sw["scope"]}')
    t.ok('haebollag-hr-v1' in sw['keys'], f'캐시 이름 haebollag-hr-v1: {sw["keys"]}')
    t.ok('/index.html' in sw['cached'] and '/manifest.json' in sw['cached'] and '/icon-192.png' in sw['cached'],
         f'SW 셸 캐시(index·manifest·icon): {sw["cached"][:6]}')
    page.reload(wait_until='networkidle')
    page.wait_for_function("() => !!navigator.serviceWorker.controller", timeout=15000)
    t.ok(page.evaluate("() => !!navigator.serviceWorker.controller"), 'reload 후 페이지가 SW 제어 중')
    goto(page)

    # 홈 화면에 추가 버튼 + 2컷 안내 (기본 = PC UA)
    t.ok(page.locator('#installBtn').is_visible() and '홈 화면에 추가' in txt(page, '#installBtn'), '홈 화면에 추가 버튼 표시(비standalone)')
    page.click('#installBtn')
    page.wait_for_selector('#installGuide:not([hidden])')
    t.ok(page.locator('#installGuide').is_visible(), '홈 화면에 추가 안내 시트 열림')
    t.ok(txt(page, '#ig-title') == '홈 화면에 추가해서 앱처럼 쓰기', f'안내 제목: {txt(page, "#ig-title")}')
    t.ok('PC 브라우저' in txt(page, '#ig-lead') and len(txt(page, '#ig-step1')) > 4 and len(txt(page, '#ig-step2')) > 4, 'PC UA 2컷 안내 문구 채움')
    t.ok(page.locator('.ig-steps li').count() == 2, '홈 화면에 추가 안내 2단계')
    check_overflow(page, '모바일 홈 화면에 추가 안내')
    page.click('.ig-ok')
    t.ok(page.locator('#installGuide').is_hidden(), '확인했어요 → 안내 시트 닫힘')
    page.click('#installBtn')
    page.wait_for_selector('#installGuide:not([hidden])')
    page.click('#ig-never')
    t.ok(page.locator('#installGuide').is_hidden() and page.locator('#installBtn').is_hidden(), '다시 보지 않기 → 안내 시트·버튼 숨김')
    page.reload(wait_until='networkidle')
    page.wait_for_function("() => document.querySelectorAll('#alertList .alert').length === 4")
    t.ok(page.locator('#installBtn').is_hidden(), '다시 보지 않기 유지(새로고침 후 버튼 숨김)')
    ctx.close()

    # iOS Safari 2컷 안내
    IOS_UA = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1'
    ctx = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, user_agent=IOS_UA)
    page = ctx.new_page()
    attach(page)
    goto(page)
    t.ok(page.locator('#installBtn').is_visible(), 'iOS Safari: 홈 화면에 추가 버튼 표시')
    page.click('#installBtn')
    page.wait_for_selector('#installGuide:not([hidden])')
    t.ok('아이폰 사파리' in txt(page, '#ig-lead'), f'iOS 안내 lead: {txt(page, "#ig-lead")}')
    t.ok('공유' in txt(page, '#ig-step1') and '홈 화면에 추가' in txt(page, '#ig-step2'),
         f'iOS 2컷: {txt(page, "#ig-step1")} / {txt(page, "#ig-step2")}')
    check_overflow(page, 'iOS 홈 화면에 추가 안내')
    page.screenshot(path=os.path.join(PREVIEW, 'pwa_install_ios_390x844.png'))
    print('  saved pwa_install_ios_390x844.png')
    ctx.close()

    # Android Chrome 2컷 안내 + beforeinstallprompt 1탭 설치
    ANDROID_UA = 'Mozilla/5.0 (Linux; Android 15; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36'
    ctx = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, user_agent=ANDROID_UA)
    page = ctx.new_page()
    attach(page)
    goto(page)
    t.ok(page.locator('#installBtn').is_visible(), 'Android: 홈 화면에 추가 버튼 표시')
    page.click('#installBtn')
    page.wait_for_selector('#installGuide:not([hidden])')
    t.ok('안드로이드 크롬' in txt(page, '#ig-lead'), f'Android 안내 lead: {txt(page, "#ig-lead")}')
    t.ok('⋮' in txt(page, '#ig-step1') and '앱 설치' in txt(page, '#ig-step2'),
         f'Android 2컷: {txt(page, "#ig-step1")} / {txt(page, "#ig-step2")}')
    check_overflow(page, 'Android 홈 화면에 추가 안내')
    page.screenshot(path=os.path.join(PREVIEW, 'pwa_install_android_390x844.png'))
    print('  saved pwa_install_android_390x844.png')
    page.click('.ig-ok')
    page.evaluate("""() => {
        window.__prompted = false;
        const e = new Event('beforeinstallprompt');
        e.prompt = () => { window.__prompted = true; return Promise.resolve(); };
        e.userChoice = Promise.resolve({ outcome: 'accepted' });
        window.dispatchEvent(e);
    }""")
    page.wait_for_timeout(50)
    t.ok(page.locator('#installBtn').is_visible(), 'beforeinstallprompt 후 버튼 표시')
    page.click('#installBtn')
    page.wait_for_timeout(100)
    t.ok(page.evaluate('() => window.__prompted === true'), 'beforeinstallprompt 있으면 클릭 1번으로 설치 prompt 호출')
    t.ok(page.locator('#installBtn').is_hidden(), '설치 수락(appinstalled/outcome accepted) → 버튼 숨김')
    ctx.close()

    browser.close()

srv.shutdown()

# =========================================================
# 최종 확인
# =========================================================
print()
t.ok(len(console_errors) == 0, f'콘솔 오류 0 (실제 {len(console_errors)}): {console_errors[:3]}')
t.ok(len(page_errors) == 0, f'페이지 오류 0 (실제 {len(page_errors)}): {page_errors[:3]}')
t.ok(len(external_reqs) == 0, f'외부 네트워크 요청 0 (완전 로컬): {external_reqs[:3]}')

for fn in SHOTS:
    p = os.path.join(PREVIEW, fn)
    t.ok(os.path.exists(p) and os.path.getsize(p) > 10000, f'스크린샷 존재: {fn} ({os.path.getsize(p) if os.path.exists(p) else 0} bytes)')

# 샘플 전용 확인: index.html 안에 실제 직원 이름이 없는지(샘플 표기만 있는지) 간단 점검
html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
t.ok('(샘플)' in html and '샘플 체험 모드 · 실데이터 미연결' in html, 'index.html 에 샘플 표기 포함')
t.ok('http://' not in html and 'https://work.haebollag.com' in html, '외부 리소스 http 링크 없음 (업무 포털 링크만 https)')

print(f'\n=== RESULT: {t.p} PASS / {t.f} FAIL ===')
if t.fails:
    print('FAILS:')
    for f in t.fails:
        print(' -', f)
    sys.exit(1)

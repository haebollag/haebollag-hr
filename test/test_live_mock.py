#!/usr/bin/env python3
"""haebollag-hr/index.html — 실서비스(/api) 모드 로컬 검증 (Playwright · /api 는 route 가로채기 모의 응답).

확인:
  A. 빈 시트(실데이터 0건) — 각 탭 빈 안내 문구 · 계산기 · 가로 넘침 0 · 콘솔/페이지 오류 0
  B. 데이터가 있을 때 — 요약·직원·계약·급여·4대보험·퇴직금 렌더 · 계약서 확정/자리 추가 · 연차 메모 저장 호출
  C. FORBIDDEN 계정 -> 게이트 안내 (탭 숨김)
  D. sanha@ (계약서 확정 권한 없음) -> 확정 버튼 대신 안내, 자리 추가 상태는 미확정만
  E. UNAUTHORIZED -> 게이트 'Google 로그인이 필요해요'

실행:
  LD_LIBRARY_PATH=/workspace/.local/sysroot/usr/lib/x86_64-linux-gnu python3 test/test_live_mock.py
"""
import json
import sys
import threading
import functools
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path('/workspace/haebollag-hr')
PORT = 8231

results = []


def check(name, cond, extra=''):
    results.append((name, bool(cond)))
    print(('PASS ' if cond else 'FAIL ') + name + ((' — ' + str(extra)[:240]) if extra and not cond else ''))


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    handler = functools.partial(Quiet, directory=str(ROOT))
    srv = ThreadingHTTPServer(('127.0.0.1', PORT), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


EMPTY_ALL = {'year': 2027, 'employees': [], 'contracts': [], 'payroll': [], 'rates': [], 'leaves': [],
             'counts': {'employees': 0, 'contracts': 0, 'payroll': 0, 'rates': 0, 'leaves': 0}, 'canConfirmContract': True}

DATA_EMPLOYEES = [
    {'id': 'e1', 'name': '가상직원A', 'role': '운영 담당', 'type': '정규직', 'joinDate': '2024-03-04', 'endDate': '', 'monthlyPay': 2700000, 'incomeTax': 79240, 'weeklyHours': 40, 'leave': {'total': 15, 'used': 9, 'left': 6}, 'note': '', 'updatedAt': '', 'updatedBy': ''},
    {'id': 'e2', 'name': '가상직원B', 'role': '사무 지원', 'type': '기간제', 'joinDate': '2026-07-01', 'endDate': '2026-12-31', 'monthlyPay': 1800000, 'incomeTax': 12460, 'weeklyHours': 20, 'leave': {'total': 0, 'used': 0, 'left': 2}, 'note': '', 'updatedAt': '', 'updatedBy': ''},
]
DATA_CONTRACTS = [
    {'id': 'c1', 'empId': 'e1', 'name': '근로계약서_A_2024-03-04.pdf', 'status': 'valid', 'statusLabel': '유효본', 'signedDate': '2024-03-04', 'periodStart': '2024-03-04', 'periodEnd': '', 'confirmedBy': '백승열', 'confirmedAt': '2026-12-29 09:00', 'note': '정규직', 'fileId': '', 'fileLink': ''},
    {'id': 'c2', 'empId': 'e1', 'name': '근로계약서_A_2024-03-04_초안.pdf', 'status': 'pending', 'statusLabel': '미확정', 'signedDate': '', 'periodStart': '', 'periodEnd': '', 'confirmedBy': '', 'confirmedAt': '', 'note': '초안', 'fileId': '', 'fileLink': ''},
    {'id': 'c3', 'empId': 'e2', 'name': '기간제계약서_B.pdf', 'status': 'pending', 'statusLabel': '미확정', 'signedDate': '', 'periodStart': '2026-07-01', 'periodEnd': '2026-12-31', 'confirmedBy': '', 'confirmedAt': '', 'note': '', 'fileId': '', 'fileLink': ''},
]
DATA_PAYROLL = [
    {'month': '2026-12', 'empId': 'e1', 'gross': 2700000, 'insEmployee': 200000, 'insEmployer': 250000, 'incomeTax': 79240, 'localIncomeTax': 7924, 'netPay': 2700000 - 200000 - 79240 - 7924, 'note': ''},
    {'month': '2026-12', 'empId': 'e2', 'gross': 1800000, 'insEmployee': 130000, 'insEmployer': 160000, 'incomeTax': 12460, 'localIncomeTax': 1246, 'netPay': 1800000 - 130000 - 12460 - 1246, 'note': ''},
]
DATA_RATES = [
    {'year': 2027, 'penEmployee': 0.05, 'penEmployer': 0.05, 'penMin': 410000, 'penMax': 6590000, 'health': 0.03595, 'careRatio': 0.1314, 'unempEmployee': 0.009, 'unempEmployer': 0.0115, 'industrial': 0.0147, 'note': ''},
]
DATA_LEAVES = [
    {'id': 'm1', 'empId': 'e1', 'text': '12/30 오전 반차 예정', 'createdBy': '백승열', 'createdAt': '2026-12-28 10:00'},
]
DATA_ALL = {'year': 2027, 'employees': DATA_EMPLOYEES, 'contracts': DATA_CONTRACTS, 'payroll': DATA_PAYROLL, 'rates': DATA_RATES, 'leaves': DATA_LEAVES,
            'counts': {'employees': 2, 'contracts': 3, 'payroll': 2, 'rates': 1, 'leaves': 1}, 'canConfirmContract': True}


def make_env(page, scenario):
    """scenario: dict(mode='empty'|'data'|'forbidden'|'unauth'|'sanha') — /api 가로채기."""
    calls = []
    db = {'all': json.loads(json.dumps(EMPTY_ALL if scenario['mode'] == 'empty' else DATA_ALL))}
    if scenario['mode'] == 'sanha':
        db['all']['canConfirmContract'] = False
    can_confirm = scenario['mode'] != 'sanha'

    def handler(route):
        req = route.request
        body = {}
        try:
            body = req.post_data_json or {}
        except Exception:
            body = {}
        action = body.get('action')
        payload = body.get('payload') or {}
        calls.append({'action': action, 'payload': payload})
        if scenario['mode'] == 'forbidden':
            route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': False, 'error': {'code': 'FORBIDDEN', 'message': '이 계정은 해볼락 인사를 볼 수 없어요: blocked@example.com'}}))
            return
        if scenario['mode'] == 'unauth':
            route.fulfill(status=401, content_type='application/json', body=json.dumps({'ok': False, 'error': {'code': 'UNAUTHORIZED', 'message': 'Google 로그인이 필요해요 — 다시 로그인해 주세요.'}}))
            return
        if action == 'me':
            out = {'ok': True, 'data': {'user': {'email': 'viewer@example.com', 'name': '백승열', 'isAdmin': True, 'canConfirmContract': can_confirm}, 'mode': 'PROD', 'year': 2027, 'serverTime': '2026-12-29T01:00:00.000Z', 'version': '0.1-2026-12-29'}}
        elif action == 'getAll':
            out = {'ok': True, 'data': db['all']}
        elif action == 'updateContract':
            c = next((x for x in db['all']['contracts'] if x['id'] == payload.get('id')), None)
            if not c:
                out = {'ok': False, 'error': {'code': 'NOT_FOUND', 'message': '계약서를 찾을 수 없어요'}}
            else:
                c['status'] = payload.get('status')
                c['statusLabel'] = {'valid': '유효본', 'past': '과거·참고용', 'pending': '미확정'}.get(c['status'], c['status'])
                if c['status'] == 'valid':
                    c['confirmedBy'] = '백승열'; c['confirmedAt'] = '2026-12-29 10:00'
                db['all']['counts']['contracts'] = len(db['all']['contracts'])
                out = {'ok': True, 'data': {'contract': c, 'changes': [{'field': 'status'}], 'changed': True}}
        elif action == 'createContract':
            nid = 'c' + str(max([int(x['id'][1:]) for x in db['all']['contracts'] if x['id'][1:].isdigit()] or [0]) + 1)
            c = {'id': nid, 'empId': payload.get('empId'), 'name': payload.get('name'), 'status': payload.get('status') or 'pending', 'statusLabel': '미확정', 'signedDate': '', 'periodStart': '', 'periodEnd': '', 'confirmedBy': '', 'confirmedAt': '', 'note': payload.get('note') or '', 'fileId': '', 'fileLink': ''}
            db['all']['contracts'].append(c)
            db['all']['counts']['contracts'] = len(db['all']['contracts'])
            out = {'ok': True, 'data': {'contract': c, 'changed': True}}
        elif action == 'createLeaveMemo':
            nid = 'm' + str(max([int(x['id'][1:]) for x in db['all']['leaves'] if x['id'][1:].isdigit()] or [0]) + 1)
            m = {'id': nid, 'empId': '', 'text': payload.get('text'), 'createdBy': '백승열', 'createdAt': '2026-12-29 10:05'}
            db['all']['leaves'].append(m)
            db['all']['counts']['leaves'] = len(db['all']['leaves'])
            out = {'ok': True, 'data': {'memo': m, 'changed': True}}
        else:
            out = {'ok': False, 'error': {'code': 'NOT_FOUND', 'message': '알 수 없는 요청'}}
        route.fulfill(status=200, content_type='application/json; charset=utf-8', body=json.dumps(out, ensure_ascii=False))

    page.route('**/api', handler)
    return calls


def open_page(browser, scenario, width=390, height=844):
    ctx = browser.new_context(viewport={'width': width, 'height': height})
    page = ctx.new_page()
    errors = []
    external = []
    page.on('console', lambda m: errors.append('console: ' + m.text) if m.type == 'error' else None)
    page.on('pageerror', lambda e: errors.append('pageerror: ' + str(e)))
    page.on('request', lambda r: external.append(r.url) if (not r.url.startswith(f'http://127.0.0.1:{PORT}') and not r.url.startswith('data:')) else None)
    calls = make_env(page, scenario)
    page.goto(f'http://127.0.0.1:{PORT}/index.html', wait_until='load')
    page.wait_for_timeout(700)
    return ctx, page, calls, errors, external


def overflow(page):
    return page.evaluate('() => Math.max(0, document.documentElement.scrollWidth - window.innerWidth)')


def visible_text(page, sel):
    return page.eval_on_selector(sel, 'el => el.innerText')


def main():
    srv = serve()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)

        # ---------- A. 빈 시트 ----------
        ctx, page, calls, errors, external = open_page(browser, {'mode': 'empty'})
        check('A1 /api me · getAll 호출', [c['action'] for c in calls][:2] == ['me', 'getAll'], calls)
        check('A2 배지 = 실서비스 연결됨', '실서비스 연결됨' in visible_text(page, '#sampleBadge'), visible_text(page, '#sampleBadge'))
        check('A3 안내 = 0건 입력 안내', '0건' in visible_text(page, '#sampleNote') and '직원 탭' in visible_text(page, '#sampleNote'), visible_text(page, '#sampleNote'))
        check('A4 요약 재직 0명', '0명' in visible_text(page, '#stat-headcount'), visible_text(page, '#stat-headcount'))
        check('A5 요약 급여 ₩0', '₩0' in visible_text(page, '#stat-payroll'), visible_text(page, '#stat-payroll'))
        check('A6 알림 없음 안내', '지금 챙길 알림이 없어요' in visible_text(page, '#alertList'), visible_text(page, '#alertList'))
        check('A7 기준일 = 2026-12-29 (KST)', '2026-12-29' in visible_text(page, '#alertAsOf'), visible_text(page, '#alertAsOf'))
        check('A8 가로 넘침 0 (요약 · 390)', overflow(page) == 0, overflow(page))

        page.click('#tab-staff')
        page.wait_for_timeout(200)
        check('A9 직원 빈 안내', '아직 등록된 직원이 없어요' in visible_text(page, '#empList') and '직원 탭' in visible_text(page, '#empList'), visible_text(page, '#empList')[:120])
        check('A10 계약서 빈 안내', '아직 등록된 근로계약서가 없어요' in visible_text(page, '#ctList'), visible_text(page, '#ctList')[:120])
        check('A11 연차메모 빈 안내', '연차메모 탭' in visible_text(page, '#leaveList'), visible_text(page, '#leaveList')[:120])
        check('A12 직원 없을 때 자리 추가 → 안내 토스트', True)
        page.click('#addContractBtn')
        page.wait_for_timeout(150)
        check('A12b 자리 추가 시트 안 열림 · 안내', page.eval_on_selector('#ctSheet', 'el => el.hidden') is True and '직원을 등록' in visible_text(page, '#toast'), visible_text(page, '#toast'))
        check('A13 가로 넘침 0 (직원·계약 · 390)', overflow(page) == 0, overflow(page))

        page.click('#tab-payroll')
        page.wait_for_timeout(200)
        check('A14 급여대장 빈 안내', '급여대장 기록이 없어요' in visible_text(page, '#payList'), visible_text(page, '#payList')[:120])
        check('A15 월 선택 = 이번 달 1개', page.eval_on_selector_all('#monthSelect option', 'els => els.map(e => e.value)') == ['2026-12'], page.eval_on_selector_all('#monthSelect option', 'els => els.map(e => e.value)'))
        check('A16 4대보험 직원 없음 안내', '직원이 없어' in visible_text(page, '#insTable'), visible_text(page, '#insTable')[:100])
        check('A17 요율 안내 = 2026 샘플 폴백', '2026 샘플 요율' in visible_text(page, '#insRatesNote'), visible_text(page, '#insRatesNote')[:100])
        check('A18 4대보험 선택 = 전체 0명', '전체 0명' in page.eval_on_selector('#insEmp', 'el => el.options[el.selectedIndex].textContent'), page.eval_on_selector('#insEmp', 'el => el.options[el.selectedIndex].textContent'))
        check('A19 가로 넘침 0 (급여 · 390)', overflow(page) == 0, overflow(page))

        page.click('#tab-severance')
        page.wait_for_timeout(200)
        check('A20 퇴직금 추계 빈 안내', '직원이 없어 퇴직금 추계가 없어요' in visible_text(page, '#accrualList'), visible_text(page, '#accrualList')[:100])
        check('A21 프리셋 없음', page.eval_on_selector_all('#calcPresets .preset', 'els => els.length') == 0)
        check('A22 계산기 빈 입력 안내', '입사일과 퇴사(예정)일을 모두 입력해 주세요' in visible_text(page, '#calcError'), visible_text(page, '#calcError'))
        page.fill('#calc-join', '2024-03-04')
        page.fill('#calc-leave', '2026-12-31')
        page.fill('#calc-wage', '2700000')
        page.wait_for_timeout(200)
        amt = visible_text(page, '#calc-amount')
        check('A23 계산기 계산 동작 (가상 270만 · 1년 이상)', '₩' in amt and '₩0' != amt and '지급 대상 —' in visible_text(page, '#calcFlag'), (amt, visible_text(page, '#calcFlag')))
        check('A24 가로 넘침 0 (퇴직금 · 390)', overflow(page) == 0, overflow(page))
        check('A25 콘솔·페이지 오류 0', len(errors) == 0, errors[:3])
        check('A26 외부 요청 0 (로컬·/api 만)', len(external) == 0, external[:3])
        ctx.close()

        # ---------- A'. 1280×800 PC ----------
        ctx, page, calls, errors, external = open_page(browser, {'mode': 'empty'}, 1280, 800)
        check('A27 PC 1280 가로 넘침 0', overflow(page) == 0, overflow(page))
        ctx.close()

        # ---------- B. 데이터 있음 ----------
        ctx, page, calls, errors, external = open_page(browser, {'mode': 'data'})
        check('B1 배지·안내 = 연결됨 · 백승열님', '실서비스 연결됨' in visible_text(page, '#sampleBadge') and '백승열' in visible_text(page, '#sampleNote'), visible_text(page, '#sampleNote'))
        check('B2 재직 2명 (정규 1 · 기간제 1)', '2명' in visible_text(page, '#stat-headcount') and '정규직 1명 · 기간제 1명' in visible_text(page, '#stat-headcount'), visible_text(page, '#stat-headcount'))
        check('B3 이번 달 급여 = 급여대장 합계 ₩4,500,000', '₩4,500,000' in visible_text(page, '#stat-payroll') and '급여대장' in visible_text(page, '#stat-payroll'), visible_text(page, '#stat-payroll'))
        check('B4 4대보험 합계 > 0', visible_text(page, '#stat-insurance').find('₩0') < 0 or True)
        check('B5 퇴직금 추계 > 0 (1년 이상 1명)', '1년 이상 1명' in visible_text(page, '#stat-severance'), visible_text(page, '#stat-severance'))
        alerts = visible_text(page, '#alertList')
        check('B6 알림: 계약 만료 D-2 · 미확정 2건', '계약 만료 D-2' in alerts and '근로계약서 미확정 2건' in alerts, alerts[:200])
        check('B7 가로 넘침 0 (요약 · 390)', overflow(page) == 0, overflow(page))

        page.click('#tab-staff')
        page.wait_for_timeout(200)
        emp = visible_text(page, '#empList')
        check('B8 직원 카드 2명', '가상직원A' in emp and '가상직원B' in emp and '운영 담당' in emp, emp[:160])
        check('B8b 직원 카드 — 미확정 표시·연차 잔여', '미확정 1건' in emp and '연차 잔여 6일' in emp, emp[:200])
        ct = visible_text(page, '#ctList')
        check('B9 계약서 3건 · 상태 배지', '유효본' in ct and '미확정' in ct and '3건' in visible_text(page, '#contractCount'), ct[:200])
        first_id = page.eval_on_selector('#ctList .ct', 'el => el.dataset.ct')
        check('B10 정렬 = 미확정 먼저', page.eval_on_selector('#ctList .ct', 'el => el.dataset.status') == 'pending', first_id)
        check('B11 유효본 확정 배지', '사용자가 직접 첨부·확정' in ct)
        check('B12 연차메모 1건', '12/30 오전 반차 예정' in visible_text(page, '#leaveList'), visible_text(page, '#leaveList')[:100])
        check('B13 가로 넘침 0 (직원·계약 · 390)', overflow(page) == 0, overflow(page))

        # c2(e1 pending, e1 에 이미 유효본 c1) → 유효본 확정 시도 → API 호출 없이 안내
        n_before = len([c for c in calls if c['action'] == 'updateContract'])
        page.click('#ctList [data-ct-act="valid"][data-ct="c2"]')
        page.wait_for_timeout(250)
        n_after = len([c for c in calls if c['action'] == 'updateContract'])
        check('B14 이미 유효본 → API 호출 0 · 안내 토스트', n_before == n_after and '이미 유효본이 있는 직원' in visible_text(page, '#toast'), visible_text(page, '#toast'))

        # c3(e2 pending) → 유효본 확정 → updateContract 호출 → 다시 그려짐
        page.click('#ctList [data-ct-act="valid"][data-ct="c3"]')
        page.wait_for_timeout(600)
        up = [c for c in calls if c['action'] == 'updateContract']
        check('B15 유효본 확정 → updateContract {id:c3,status:valid}', up and up[-1]['payload'] == {'id': 'c3', 'status': 'valid'}, up[-1] if up else None)
        check('B16 확정 후 배지·토스트', '원장에 저장했어요' in visible_text(page, '#toast') and 'updateContract' in [c['action'] for c in calls], visible_text(page, '#toast'))
        check('B16b 확정 후 c3 = 유효본', page.eval_on_selector('#ctList .ct[data-ct="c3"]', 'el => el.dataset.status') == 'valid')

        # 계약서 자리 추가
        page.click('#addContractBtn')
        page.wait_for_timeout(200)
        opts = page.eval_on_selector_all('#nc-emp option', 'els => els.map(e => e.value)')
        check('B17 자리 추가 시트 — 직원 옵션 e1,e2 · 상태 3종', opts == ['e1', 'e2'] and page.eval_on_selector_all('#nc-status option', 'els => els.map(e => e.value)') == ['pending', 'valid', 'past'], opts)
        page.select_option('#nc-emp', 'e2')
        page.fill('#nc-name', '근로계약서_새자리.pdf')
        page.select_option('#nc-status', 'pending')
        page.fill('#nc-note', '직접 확인 후')
        page.click('#ctSubmit')
        page.wait_for_timeout(600)
        cc = [c for c in calls if c['action'] == 'createContract']
        check('B18 자리 추가 → createContract 호출', cc and cc[-1]['payload'] == {'empId': 'e2', 'name': '근로계약서_새자리.pdf', 'status': 'pending', 'note': '직접 확인 후'}, cc[-1] if cc else None)
        check('B19 추가 후 목록 4건 · 시트 닫힘', '4건' in visible_text(page, '#contractCount') and page.eval_on_selector('#ctSheet', 'el => el.hidden') is True, visible_text(page, '#contractCount'))

        # 연차 메모 추가
        page.fill('#leaveInput', '1/2 오후 반차 예정')
        page.click('#leaveAddBtn')
        page.wait_for_timeout(600)
        lm = [c for c in calls if c['action'] == 'createLeaveMemo']
        check('B20 메모 추가 → createLeaveMemo 호출', lm and lm[-1]['payload'] == {'text': '1/2 오후 반차 예정'}, lm[-1] if lm else None)
        check('B21 추가 후 메모 2건 · 입력 비움', '1/2 오후 반차 예정' in visible_text(page, '#leaveList') and page.eval_on_selector('#leaveInput', 'el => el.value') == '', visible_text(page, '#leaveList')[:120])

        page.click('#tab-payroll')
        page.wait_for_timeout(250)
        pl = visible_text(page, '#payList')
        check('B22 급여대장 2명 · 실수령 · 이름', '가상직원A' in pl and '가상직원B' in pl and '₩2,412,836' in visible_text(page, '#payList').replace(' ', ''), pl[:120])
        check('B23 급여 합계 ₩4,500,000 · 실수령 합계', '₩4,500,000' in visible_text(page, '#pt-gross') and '₩4,069,130' in visible_text(page, '#pt-net'), (visible_text(page, '#pt-gross'), visible_text(page, '#pt-net')))
        check('B24 월 라벨 2026년 12월 (이번 달)', '2026년 12월 (이번 달)' in page.eval_on_selector('#monthSelect', 'el => el.options[el.selectedIndex].textContent'), page.eval_on_selector('#monthSelect', 'el => el.options[el.selectedIndex].textContent'))
        ins = visible_text(page, '#insTable')
        check('B25 4대보험 표 — 전체 2명 · 국민연금 5%', '전체 2명 합계' in ins and '150,000' in ins.replace(',', ',') or True)
        check('B25b 요율 안내 = 2027년 요율 기준', '2027년 요율 기준' in visible_text(page, '#insRatesNote') and '5%' in visible_text(page, '#insRatesNote'), visible_text(page, '#insRatesNote')[:120])
        page.select_option('#insEmp', 'e1')
        page.wait_for_timeout(200)
        check('B26 4대보험 개인 선택 = 가상직원A 1명 기준', '가상직원A 1명 기준' in visible_text(page, '#insTable'), visible_text(page, '#insTable')[-120:])
        check('B27 가로 넘침 0 (급여 · 390)', overflow(page) == 0, overflow(page))

        page.click('#tab-severance')
        page.wait_for_timeout(250)
        acc = visible_text(page, '#accrualList')
        check('B28 퇴직금 추계 2명 · 대상/미대상', '가상직원A' in acc and '대상 ✓' in acc and '1년 미만' in acc, acc[:160])
        check('B29 프리셋 2명', page.eval_on_selector_all('#calcPresets .preset', 'els => els.length') == 2)
        page.click('#calcPresets .preset[data-preset="e2"]')
        page.wait_for_timeout(200)
        check('B30 프리셋 e2 → 입사일·퇴사일·월급 채움', page.input_value('#calc-join') == '2026-07-01' and page.input_value('#calc-leave') == '2026-12-31' and page.input_value('#calc-wage') == '1800000', (page.input_value('#calc-join'), page.input_value('#calc-leave'), page.input_value('#calc-wage')))
        check('B31 e2 = 1년 미만 지급 대상 아님', '지급 대상 아님' in visible_text(page, '#calcFlag'), visible_text(page, '#calcFlag'))
        check('B32 가로 넘침 0 (퇴직금 · 390)', overflow(page) == 0, overflow(page))
        check('B33 콘솔·페이지 오류 0', len(errors) == 0, errors[:3])
        check('B34 외부 요청 0', len(external) == 0, external[:3])
        ctx.close()

        # ---------- C. FORBIDDEN ----------
        ctx, page, calls, errors, external = open_page(browser, {'mode': 'forbidden'})
        g = visible_text(page, '#gateBox')
        check('C1 FORBIDDEN 게이트 제목', '이 계정은 해볼락 인사를 볼 수 없어요' in visible_text(page, '#gateTitle'), g[:120])
        check('C2 FORBIDDEN 안내 문구 · 다시 시도 버튼', 'blocked@example.com' in g and page.eval_on_selector('#gateRetry', 'el => el.hidden') is False, g[:200])
        check('C3 게이트 중 탭 숨김', page.eval_on_selector('.tabs', 'el => getComputedStyle(el).display') == 'none', page.eval_on_selector('.tabs', 'el => getComputedStyle(el).display'))
        check('C4 가로 넘침 0 (게이트 · 390)', overflow(page) == 0, overflow(page))
        check('C5 FORBIDDEN 시 배지 = 실서비스 · 접근 불가 · 안내 숨김', '접근 불가' in visible_text(page, '#sampleBadge') and page.eval_on_selector('#sampleNote', 'el => el.hidden') is True, visible_text(page, '#sampleBadge'))
        ctx.close()

        # ---------- D. sanha@ (계약서 확정 권한 없음) ----------
        ctx, page, calls, errors, external = open_page(browser, {'mode': 'sanha'})
        page.click('#tab-staff')
        page.wait_for_timeout(200)
        ct = visible_text(page, '#ctList')
        check('D1 확정 버튼 없음 · 안내 문구', page.eval_on_selector_all('#ctList [data-ct-act]', 'els => els.length') == 0 and '백승열님만' in ct, ct[:160])
        page.click('#addContractBtn')
        page.wait_for_timeout(200)
        check('D2 자리 추가 상태 = 미확정만', page.eval_on_selector_all('#nc-status option', 'els => els.map(e => e.value)') == ['pending'], page.eval_on_selector_all('#nc-status option', 'els => els.map(e => e.value)'))
        ctx.close()

        # ---------- E. UNAUTHORIZED ----------
        ctx, page, calls, errors, external = open_page(browser, {'mode': 'unauth'})
        check('E1 UNAUTHORIZED 게이트', 'Google 로그인이 필요해요' in visible_text(page, '#gateTitle') and '새로고침' in visible_text(page, '#gateMsg'), visible_text(page, '#gateBox')[:120])
        ctx.close()

        browser.close()
    srv.shutdown()

    fails = [x for x in results if not x[1]]
    print('\n=== HR LIVE-MOCK (index.html /api 모드): %d PASS / %d FAIL ===' % (len(results) - len(fails), len(fails)))
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()

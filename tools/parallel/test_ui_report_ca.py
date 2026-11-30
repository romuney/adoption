#!/usr/bin/env python3
"""Сохранённая ЦА отчёта (custom CA) на собранном JS 4: подстановка, бейдж, пометка каталога, окно сохранения и снятия.

Боевой n8n НЕ вызывается: запросы к webhook перехватывает Playwright и отвечает по сценарию (200, replay, 409,
403, обрыв сети). Проверяется и вид запроса: POST, Content-Type text/plain, тело по контракту задания (§4).

  python3 tools/parallel/test_ui_report_ca.py            # после сборки build_ui.py
"""
import copy, json, re
from pathlib import Path
from playwright.sync_api import sync_playwright
from test_ui import rows as transport_rows, scripts as transport_scripts, doc, response_for
from ui_report_ca import TA_URL

OWNER, REP, STALE_REP, PLAIN_REP = 'own3', '4', '3', '5'   # отчёты первой страницы мока; own3 — владелец отчёта 4
TA = {REP: dict(v=2, org=['Блок 4'], spec=['Спец 1'], head=['n'], by='a.petrova', at='2026-11-30 10:00:00', size=12, comment='Для аналитиков'),
      STALE_REP: dict(v=1, spec=['Спец 999'], by='b.ivanov', at='2026-11-01 09:00:00', size=0, comment='')}


def head_rows():
    rows = copy.deepcopy(transport_rows['head'])
    for rid, t in TA.items():
        j = {k: t.get(k, []) for k in ['org', 'spec', 'stream', 'hq', 'it', 'head', 'adg']}
        j.update(by=t['by'], at=t['at'], size=t['size'], comment=t['comment'])
        rows.append({'section': 'ta', 'g': '', 'k': rid, 'parent': json.dumps(j, ensure_ascii=False), 'n': t['v']})
    return rows


def cat_rows(me):
    rows = copy.deepcopy(transport_rows['cat'])
    for r in rows:
        if r['section'] == 'me':
            r['k'] = me
    return rows


def run(browser, me, scale=1):
    page = browser.new_page(viewport={'width': 1500, 'height': 1000}, reduced_motion='reduce', device_scale_factor=scale)
    errors, calls, plan = [], [], []
    page.on('pageerror', lambda e: errors.append(str(e)))

    def webhook(route):
        req = route.request
        calls.append(dict(method=req.method, ctype=req.headers.get('content-type', ''), body=json.loads(req.post_data or 'null'),
                          headers=sorted(k for k in req.headers if k.lower().startswith('x-'))))
        step = plan.pop(0) if plan else ('abort',)
        if step[0] == 'abort':
            route.abort(); return
        route.fulfill(status=step[0], headers={'Access-Control-Allow-Origin': '*', 'Content-Type': 'application/json'}, body=json.dumps(step[1]))
    page.route(TA_URL, webhook)
    page.set_content('<html><body style="margin:0"><iframe name="report" sandbox="allow-scripts" style="width:1480px;height:980px;border:0"></iframe>'
                     '<iframe name="cat" sandbox="allow-scripts" style="height:2px;width:2px;opacity:0"></iframe>'
                     '<iframe name="one" sandbox="allow-scripts" style="height:2px;width:2px;opacity:0"></iframe></body></html>')
    cat_data = cat_rows(me)
    for part, data in [('cat', cat_data), ('one', transport_rows['one'])]:
        page.locator('iframe[name="' + part + '"]').evaluate('(el,html)=>el.srcdoc=html', doc(part, transport_scripts[part], data))
    html = ('<!doctype html><html><head><meta charset="utf-8"><style>html,body{height:100%;margin:0}div[_echarts_instance_]{height:100%;position:relative}</style></head><body>'
            '<div _echarts_instance_="x"></div><script>var data=' + json.dumps(head_rows(), ensure_ascii=False) + ';var emitted=[];var applyCrossFilter=function(m){emitted.push(m)};</script>'
            '<script>' + transport_scripts['head'].replace('</script', '<\\/script') + '</script></body></html>')
    page.locator('iframe[name=report]').evaluate('(el,html)=>el.srcdoc=html', html)
    fr = page.frame(name='report')
    fr.wait_for_selector('.pa-next-ready', timeout=30000)

    def pump():
        # ответить загрузчикам на текущие маски, пока есть запросы в полёте
        for _ in range(6):
            page.wait_for_timeout(60)
            flight = fr.evaluate('Object.keys(window.__paNext.flight||{}).filter(k=>window.__paNext.flight[k])')
            queued = fr.evaluate('Object.keys(window.__paNext.queue||{}).length')
            if not flight and not queued:
                return
            masks = fr.evaluate('window.__paNext.masks')
            for part in flight:
                rows = response_for(part, masks, 'd')
                if part == 'cat':
                    for r in rows:
                        if r['section'] == 'me': r['k'] = me
                page.frame(name=part).evaluate('(payload)=>{data=payload;' + transport_scripts[part] + '}', rows)
        raise AssertionError('запросы не завершились')

    def applied():
        return fr.evaluate('(()=>{var a=window.__pvtState.phead.applied;return {org:a.org,spec:a.spec,stream:a.stream,hq:a.hq,it:a.it,heads:a.heads,adg:a.adg}})()')

    def ca_mask():
        m = fr.evaluate('emitted.length?emitted[emitted.length-1]:[]')
        return {f['column']: sorted(f['value']) for f in m if f['column'].startswith('ca_')}

    def bar():
        return fr.locator('.phead-bar').inner_text()

    def click_rep(rid, shift=False):
        fr.locator('.prb-urow[data-rep="' + rid + '"]').first.click(modifiers=['Shift'] if shift else [])
        page.wait_for_timeout(80); pump(); page.wait_for_timeout(80)
    return page, fr, errors, calls, plan, pump, applied, ca_mask, bar, click_rep


def main():
    out = []
    with sync_playwright() as p:
        exe = next((x for x in ['/usr/bin/chromium', '/opt/pw-browsers/chromium'] if Path(x).exists()), None)   # как остальные test_ui_*; облако — /opt/pw-browsers
        browser = p.chromium.launch(executable_path=exe, headless=True)
        page, fr, errors, calls, plan, pump, applied, ca_mask, bar, click_rep = run(browser, OWNER)
        # 1. Без выбора — подстановки нет; в каталоге пометки «ЦА» (устаревшая — с предупреждением).
        assert 'ЦА отчёта' not in bar() and ca_mask() == {}, bar()
        flag = fr.locator('.prb-urow[data-rep="' + REP + '"] .prb-rflag.ta')
        assert flag.count() == 1 and 'v2' in (flag.get_attribute('data-tip') or ''), 'пометка каталога'
        assert fr.locator('.prb-urow[data-rep="' + STALE_REP + '"] .prb-rflag.ta.warn').count() == 1
        assert fr.locator('.prb-urow[data-rep="' + PLAIN_REP + '"] .prb-rflag.ta').count() == 0
        out.append('каталог: пометка «ЦА» у отчётов с ЦА, у устаревшей — предупреждение; без выбора ничего не подставляется')
        # 2. Выбор одного отчёта с ЦА — подстановка тем же путём, что «Применить».
        click_rep(REP)
        assert applied() == dict(org=['Блок 4'], spec=['Спец 1'], stream=[], hq=[], it=[], heads='n', adg=[]), applied()
        assert ca_mask() == {'ca_org_f': ['Блок 4'], 'ca_spec_f': ['Спец 1'], 'ca_head_f': ['n']}, ca_mask()
        em = fr.locator('.phead-ttl em.ta')
        assert em.count() == 1 and 'ЦА отчёта · v2' in em.inner_text()
        save = fr.locator('[data-ta-save]')
        assert save.get_attribute('aria-disabled') == 'true' and fr.locator('[data-ta-drop]').count() == 1
        out.append('выбор отчёта с ЦА: условия подставлены и ушли в фильтры ca_*_f, бейдж «ЦА отчёта · v2»; владельцу — «Снять ЦА», сохранять нечего')
        page.screenshot(path='/tmp/pa-next-report-ca-applied.png')
        # 3. «Сбросить» — ЦА снята на время; «Вернуть ЦА отчёта» — снова она.
        fr.locator('[data-careset]').click(); pump()
        assert ca_mask() == {} and 'ЦА отчёта снята на время' in bar(), bar()
        fr.locator('[data-ta-restore]').click(); pump()
        assert ca_mask() == {'ca_org_f': ['Блок 4'], 'ca_spec_f': ['Спец 1'], 'ca_head_f': ['n']}
        out.append('«Сбросить» снимает ЦА отчёта на время, «Вернуть ЦА отчёта» подставляет её снова')
        # 4. Устаревшая ЦА подставляется с пометкой «устарела».
        click_rep(STALE_REP)
        assert 'устарела' in fr.locator('.phead-ttl em.ta').inner_text()
        # отчёт без ЦА: подстановка снимается (было авто)
        click_rep(PLAIN_REP)
        assert ca_mask() == {} and fr.locator('.phead-ttl em.ta').count() == 0
        out.append('устаревшая ЦА подставляется с пометкой; переход на отчёт без ЦА возвращает «по правам»')
        # 5. Несколько отчётов — подсказка, без подстановки.
        click_rep(REP); click_rep(STALE_REP, shift=True)
        assert 'У 2 из 2 отчётов есть своя ЦА' in bar() and ca_mask() == {}, (bar(), ca_mask())
        out.append('несколько отчётов: подсказка «У 2 из 2 отчётов есть своя ЦА», ничего не подставлено')
        # 6. Свои условия → «Не совпадает», сохранение владельцем: вид запроса, 200 → бейдж v3.
        click_rep(REP)
        fr.evaluate("(()=>{var s=window.__pvtState.phead;s.draft.spec=['Спец 0'];s.taApi.render();})()")
        fr.locator('[data-caapply]').click(); pump()
        assert 'Не совпадает с ЦА отчёта' in bar()
        assert fr.locator('[data-ta-save]').get_attribute('aria-disabled') is None
        fr.locator('[data-ta-save]').click()
        dlg = fr.locator('.pa-next-ta-dlg')
        dlg.wait_for()
        assert 'Сейчас у отчёта v2' in dlg.inner_text() and 'Специализация' in dlg.inner_text()
        dlg.locator('textarea').fill('  Для аналитиков блока 4  ')
        plan.append((200, {'ok': True, 'action': 'save', 'dashboard_id': int(REP), 'version': 3, 'saved_by': OWNER, 'saved_at': '2026-11-30T12:00:00Z', 'ca_size': 7, 'sync': 'scheduled'}))
        dlg.locator('[data-ta-act=send]').click()
        dlg.wait_for(state='detached')
        c = calls[-1]
        assert c['method'] == 'POST' and c['ctype'].startswith('text/plain') and not c['headers'], c
        b = c['body']
        assert b['action'] == 'save' and b['login'] == OWNER and b['dashboard_id'] == int(REP) and b['expected_version'] == 2, b
        assert re.fullmatch(r'[0-9a-f-]{36}', b['request_id']) and b['comment'] == 'Для аналитиков блока 4', b
        assert b['filters'] == {'org': ['Блок 4'], 'spec': ['Спец 0'], 'stream': [], 'hq': [], 'it': [], 'head': ['n'], 'adg': []}, b['filters']
        assert isinstance(b['ca_size'], int) and 'login' not in b['filters'] and 'master' not in b['filters']
        assert 'ЦА отчёта · v3' in fr.locator('.phead-ttl em.ta').inner_text() and 'у остальных — в течение 30 минут' in bar()
        assert 'v3' in fr.locator('.prb-urow[data-rep="' + REP + '"] .prb-rflag.ta').get_attribute('data-tip')
        out.append('сохранение: POST text/plain без своих заголовков, тело по контракту (head, строки по алфавиту, expected_version 2, uuid, ca_size целое); 200 → бейдж v3 и пометка каталога v3')
        # 7. 409 → текст, «Сохранить поверх v5» с ТЕМ ЖЕ request_id; обрыв сети и 403 — окно и условия на месте.
        fr.evaluate("(()=>{var s=window.__pvtState.phead;s.draft.spec=[];s.taApi.render();})()")
        fr.locator('[data-caapply]').click(); pump()
        fr.locator('[data-ta-save]').click(); dlg.wait_for()
        plan.extend([('abort',), (403, {'ok': False, 'error': 'not_owner', 'detail': {'owners': ['own3', 'own21']}}),
                     (409, {'ok': False, 'error': 'version_conflict', 'detail': {'current_version': 5, 'saved_by': 'd.sokolov'}}),
                     (200, {'ok': True, 'replay': True, 'action': 'save', 'dashboard_id': int(REP), 'version': 6, 'saved_by': OWNER, 'saved_at': '2026-11-30T12:05:00Z'})])
        send = dlg.locator('[data-ta-act=send]')
        send.click(); fr.wait_for_function("document.querySelector('.pa-next-ta-dlg [role=alert]').textContent.indexOf('Не удалось сохранить')>=0")
        send.click(); fr.wait_for_function("document.querySelector('.pa-next-ta-dlg [role=alert]').textContent.indexOf('own3, own21')>=0")
        send.click(); fr.wait_for_function("document.querySelector('.pa-next-ta-dlg [role=alert]').textContent.indexOf('d.sokolov сохранил v5')>=0")
        assert dlg.locator('[data-ta-act=over]').inner_text() == 'Сохранить поверх v5'
        assert applied()['spec'] == [] and applied()['org'] == ['Блок 4'], 'условия не пропали'
        dlg.locator('[data-ta-act=over]').click(); dlg.wait_for(state='detached')
        ids = {x['body']['request_id'] for x in calls[-4:]}
        assert len(ids) == 1 and calls[-1]['body']['expected_version'] == 5 and calls[-2]['body']['expected_version'] == 3, [x['body']['expected_version'] for x in calls[-4:]]
        assert 'ЦА отчёта · v6' in fr.locator('.phead-ttl em.ta').inner_text()
        out.append('ошибки: сеть → «Не удалось сохранить», 403 → список владельцев, 409 → «d.sokolov сохранил v5» и «Сохранить поверх v5»; все попытки окна — один request_id; replay 200 → v6')
        # 8. Снятие: 200 → бейдж и пометка уходят; следующая версия ожидается от версии снятия.
        fr.locator('[data-ta-drop]').click(); dlg.wait_for()
        plan.append((200, {'ok': True, 'action': 'deactivate', 'dashboard_id': int(REP), 'version': 7, 'saved_by': OWNER, 'saved_at': '2026-11-30T12:10:00Z'}))
        dlg.locator('[data-ta-act=send]').click(); dlg.wait_for(state='detached')
        b = calls[-1]['body']
        assert b['action'] == 'deactivate' and b['expected_version'] == 6 and set(b) == {'action', 'login', 'request_id', 'dashboard_id', 'expected_version'}, b
        assert fr.locator('.phead-ttl em.ta').count() == 0 and fr.locator('.prb-urow[data-rep="' + REP + '"] .prb-rflag.ta').count() == 0
        fr.locator('[data-ta-save]').click(); dlg.wait_for()
        plan.append((200, {'ok': True, 'action': 'save', 'dashboard_id': int(REP), 'version': 8, 'saved_by': OWNER, 'saved_at': '2026-11-30T12:15:00Z'}))
        dlg.locator('[data-ta-act=send]').click(); dlg.wait_for(state='detached')
        assert calls[-1]['body']['expected_version'] == 7
        out.append('снятие: тело без filters / ca_size / comment, бейдж и пометка ушли; новое сохранение ждёт версию снятия (7)')
        # 9. Список людей не сохраняется.
        fr.evaluate("(()=>{var s=window.__pvtState.phead;s.draft.people=['u1'];s.draft.peopleMode='login';s.taApi.render();})()")
        fr.locator('[data-caapply]').click(); pump()
        assert fr.locator('[data-ta-save]').get_attribute('aria-disabled') == 'true'
        assert 'Списки людей' in (fr.locator('[data-ta-save]').get_attribute('data-tip') or '')
        out.append('со списком людей кнопка сохранения выключена с объяснением')
        assert not errors, errors
        page.close()
        # 10. Не владелец: бейдж и подстановка есть, кнопок сохранения нет.
        page, fr, errors, calls, plan, pump, applied, ca_mask, bar, click_rep = run(browser, 'own99')
        click_rep(REP)
        assert 'ЦА отчёта · v2' in fr.locator('.phead-ttl em.ta').inner_text() and fr.locator('[data-ta-save],[data-ta-drop]').count() == 0
        assert not errors and not calls, (errors, calls)
        out.append('не владелец: ЦА отчёта подставляется, кнопок сохранения и снятия нет, запросов во флоу нет')
        browser.close()
    for line in out:
        print('PASS:', line)


if __name__ == '__main__':
    main()

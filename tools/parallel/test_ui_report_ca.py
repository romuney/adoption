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


def run(browser, me, scale=1, head_mut=None, wait=True, one_mut=None):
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
            '<div _echarts_instance_="x"></div><script>var data=' + json.dumps((head_mut or (lambda r: r))(head_rows()), ensure_ascii=False) + ';var emitted=[];var applyCrossFilter=function(m){emitted.push(m)};var opened=[];var openLink=function(u){opened.push(u)};</script>'
            '<script>' + transport_scripts['head'].replace('</script', '<\\/script') + '</script></body></html>')
    page.locator('iframe[name=report]').evaluate('(el,html)=>el.srcdoc=html', html)
    fr = page.frame(name='report')
    if wait:
        fr.wait_for_selector('.pa-next-ready', timeout=30000)
    else:
        fr.wait_for_selector('.pa-next-shell', timeout=30000)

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
                if part == 'one' and one_mut:
                    rows = one_mut(rows)
                page.frame(name=part).evaluate('(payload)=>{data=payload;' + transport_scripts[part] + '}', rows)
        raise AssertionError('запросы не завершились')

    def applied():
        return fr.evaluate('(()=>{var a=window.__pvtState.phead.applied;return {org:a.org,spec:a.spec,stream:a.stream,hq:a.hq,it:a.it,heads:a.heads,adg:a.adg}})()')

    def ca_mask():
        m = fr.evaluate('emitted.length?emitted[emitted.length-1]:[]')
        return {f['column']: sorted(f['value']) for f in m if f['column'].startswith('ca_')}

    def bar():
        return fr.locator('.phead-bar').inner_text()

    def click_rep(rid, shift=False, settle=False):
        fr.locator('.prb-urow[data-rep="' + rid + '"]').first.click(modifiers=['Shift'] if shift else [])
        page.wait_for_timeout(80); pump(); page.wait_for_timeout(80)
        if settle:
            # выбор каталога уходит панели с задержкой (debounce): дождаться запроса, ответить, дождаться готовности панели
            fr.wait_for_function("window.__paNext.masks.cat && window.__paNext.masks.cat.length > 0", timeout=5000); pump()
            fr.wait_for_function("document.querySelector('[data-pa-next-host=one]').getAttribute('data-pa-next-state') === 'ready'", timeout=5000)
    return page, fr, errors, calls, plan, pump, applied, ca_mask, bar, click_rep


def main():
    out = []
    TA_MASK = {'ca_org_f': ['Блок 4'], 'ca_spec_f': ['Спец 1'], 'ca_head_f': ['n']}
    with sync_playwright() as p:
        exe = next((x for x in ['/usr/bin/chromium', '/opt/pw-browsers/chromium'] if Path(x).exists()), None)   # как остальные test_ui_*; облако — /opt/pw-browsers
        browser = p.chromium.launch(executable_path=exe, headless=True)
        def narrow(rows):
            # ЦА мока «почти вся компания» — для разбивки по ЦА порог широкой ЦА выше 100 %
            for r in rows:
                if r['section'] == 'sj':
                    j = json.loads(r['k']); j['wide'] = 1.01; r['k'] = json.dumps(j, ensure_ascii=False)
            return rows
        page, fr, errors, calls, plan, pump, applied, ca_mask, bar, click_rep = run(browser, OWNER, one_mut=narrow)

        def own(spec, org=('Блок 4',), heads='n'):
            # свои условия строки «Целевая аудитория» → «Применить»
            fr.evaluate("([o,sp,h])=>{var s=window.__pvtState.phead;s.draft.org=o;s.draft.spec=sp;s.draft.heads=h;s.taApi.render();}", [list(org), list(spec), heads])
            fr.locator('[data-caapply]').click(); pump()

        def tab():
            fr.locator('.pone-sub-tab[data-view="view:path"]').click(); page.wait_for_timeout(120)
            return fr.locator('.pa-next-ta')

        def alert_has(text):
            fr.wait_for_function("t=>{var e=document.querySelector('.pa-next-ta-err');return !!e&&e.textContent.indexOf(t)>=0}", arg=text)
        # 1. Каталог: пометки; без выбора ЦА отчёта не действует.
        assert 'ЦА отчёта' not in bar() and ca_mask() == {}, bar()
        flag = fr.locator('.prb-urow[data-rep="' + REP + '"] .prb-rflag.ta')
        assert flag.count() == 1 and 'v2' in (flag.get_attribute('data-tip') or ''), 'пометка каталога'
        assert fr.locator('.prb-urow[data-rep="' + STALE_REP + '"] .prb-rflag.ta.warn').count() == 1
        assert fr.locator('.prb-urow[data-rep="' + PLAIN_REP + '"] .prb-rflag.ta').count() == 0
        out.append('каталог: пометка «ЦА» у отчётов с ЦА, у устаревшей — предупреждение; без выбора ЦА отчёта не действует')
        # 2. Один отчёт с ЦА (02.12): фильтры НЕ меняются (все зрители), ЦА только подсвечена; бейдж; кнопок в строке нет.
        click_rep(REP)
        assert ca_mask() == {}, ca_mask()
        assert applied() == dict(org=[], spec=[], stream=[], hq=[], it=[], heads='', adg=[]), applied()
        assert 'ЦА отчёта · v2' in fr.locator('.phead-ttl em.ta').inner_text() and 'в ЦА отчёта' in bar()
        assert 'всех зрителей' in (fr.locator('.phead-ttl em.ta').get_attribute('data-tip') or '')
        assert fr.locator('.pa-next-head [data-ta-panel],.pa-next-head [data-ta-save]').count() == 0
        out.append('один отчёт с ЦА: фильтры не меняются — видны все зрители, ЦА отчёта подсвечена (бейдж «ЦА отчёта · v2»); кнопок в строке нет')
        # 2б. Колонка «ЦА» каталога: у подтверждённой ЦА — ✓, у остальных — бледно, «по правам».
        ok_td = fr.locator('.prb-urow[data-rep="' + REP + '"] td.pa-next-cov-ok')
        assert ok_td.count() == 1 and '✓' not in ok_td.inner_text() and ok_td.evaluate('e=>getComputedStyle(e).fontWeight') == '700'
        assert fr.locator('.prb-urow[data-rep="' + PLAIN_REP + '"] td.pa-next-cov-ok').count() == 0
        assert 'по правам' in (fr.locator('.prb-urow[data-rep="' + PLAIN_REP + '"] td.pa-next-cov-acc').first.get_attribute('data-tip') or '')
        out.append('колонка «ЦА» каталога: процент по ЦА владельца — зелёный жирный, без лишних символов; «по правам» — серый')
        # 2в. Динамика: у отчёта с ЦА по умолчанию «По ЦА» (из ЦА / вне ЦА), переключатель «По новизне».
        # выбор каталога уходит панели с задержкой (debounce): дождаться запроса и ответить
        fr.wait_for_function("window.__paNext.masks.cat && window.__paNext.masks.cat.length > 0", timeout=5000); pump()
        fr.wait_for_function("document.querySelector('[data-pa-next-host=one]').getAttribute('data-pa-next-state') === 'ready'", timeout=5000)
        fr.locator('.pone-sub-tab[data-view="view:dyn"]').click(); page.wait_for_timeout(150)
        dsp = fr.locator('.pa-next-dsplit')
        assert dsp.count() == 1 and 'active' in (fr.locator('[data-dsplit=nov]').get_attribute('class') or ''), 'по умолчанию — по новизне'
        assert fr.locator('[data-leg=new]').count() == 1
        fr.locator('[data-dsplit=ca]').click(); page.wait_for_timeout(100)
        assert fr.locator('[data-legca=ca]').count() == 1 and 'ЦА —' not in fr.locator('.pone-legend').inner_text()
        bk = json.loads(fr.locator('rect[data-dyn=users]').get_attribute('data-bk'))
        assert all(b['ca'] is not None and b['ca'] + b['ou'] == b['u'] for b in bk), bk[:3]
        fr.locator('[data-dsplit=nov]').click(); page.wait_for_timeout(100)
        assert fr.locator('[data-leg=new]').count() == 1 and fr.locator('[data-legca]').count() == 0
        page.screenshot(path='/tmp/pa-next-report-ca-dyn.png')
        out.append('«Динамика»: по умолчанию «По новизне», переключатель «По ЦА» виден сразу; по ЦА — из ЦА + вне ЦА = все пользователи шага, без отдельной пилюли доли')
        # 3. Вкладка «Настрой свою ЦА»: всех зрителей, ЦА подсвечена; «Показать только ЦА отчёта» — явный фильтр пилюлями.
        t = tab()
        tb = fr.locator('.pone-sub-tab[data-view="view:path"]').inner_text()
        assert 'Настрой свою ЦА' in tb and fr.locator('svg[data-fn]').count() == 1, tb
        assert 'показывает всех зрителей' in t.inner_text() and 'Ты владелец' in t.inner_text()
        assert fr.locator('[data-ta-panel=save]').is_disabled()
        page.screenshot(path='/tmp/pa-next-report-ca-tab.png')
        fr.locator('[data-ta-panel=only]').click(); pump()
        assert ca_mask() == TA_MASK and applied()['spec'] == ['Спец 1'], ca_mask()
        assert 'только ЦА отчёта' in fr.locator('.phead-ttl em.ta').inner_text()
        fr.locator('[data-ta-panel=all]').click(); pump()
        assert ca_mask() == {} and applied()['spec'] == []
        out.append('вкладка «Настрой свою ЦА»: «Показать только ЦА отчёта» ставит её условия в строку пилюлями (явный фильтр), «Показать всех зрителей» снимает')
        # 4. Свои условия сужают зрителей; разница с ЦА отчёта видна; «Сбросить» — снова все.
        own([])
        assert ca_mask() == {'ca_org_f': ['Блок 4'], 'ca_head_f': ['n']} and fr.locator('.phead-ttl em.ta').count() == 0, ca_mask()
        assert 'сужены твоими условиями' in t.inner_text() and fr.locator('.pa-next-ta-chip.del').count() == 1
        fr.locator('[data-careset]').click(); pump()
        assert ca_mask() == {}
        out.append('свои условия строки сужают зрителей (вкладка показывает разницу с ЦА отчёта); «Сбросить» — снова все зрители')
        # 5. Устаревшая, отчёт без ЦА, несколько отчётов — фильтры не трогаются.
        click_rep(STALE_REP)
        assert 'устарела' in fr.locator('.phead-ttl em.ta').inner_text() and ca_mask() == {}
        click_rep(PLAIN_REP)
        assert ca_mask() == {} and fr.locator('.phead-ttl em.ta').count() == 0
        click_rep(REP); click_rep(STALE_REP, shift=True)
        assert ca_mask() == {} and 'Выбери в каталоге один отчёт' in tab().inner_text()
        out.append('устаревшая ЦА — «устарела»; отчёт без ЦА — по правам; несколько отчётов — вкладка просит выбрать один; фильтры не трогаются')
        # 6. Сохранение из вкладки: вид запроса, 200 → v3 везде.
        click_rep(REP); own(['Спец 0']); t = tab()
        assert not fr.locator('[data-ta-panel=save]').is_disabled()
        fr.locator('.pa-next-ta-comment').fill('  Для аналитиков блока 4  ')
        plan.append((200, {'ok': True, 'action': 'save', 'dashboard_id': int(REP), 'version': 3, 'saved_by': OWNER, 'saved_at': '2026-11-30T12:00:00Z', 'ca_size': 7, 'sync': 'scheduled'}))
        fr.locator('[data-ta-panel=save]').click()
        fr.wait_for_function("document.querySelector('.pa-next-ta')&&document.querySelector('.pa-next-ta').textContent.indexOf('Сохранено как v3')>=0")
        c = calls[-1]
        assert c['method'] == 'POST' and c['ctype'].startswith('text/plain') and not c['headers'], c
        b = c['body']
        assert b['action'] == 'save' and b['login'] == OWNER and b['dashboard_id'] == int(REP) and b['expected_version'] == 2, b
        assert re.fullmatch(r'[0-9a-f-]{36}', b['request_id']) and b['comment'] == 'Для аналитиков блока 4', b
        assert b['filters'] == {'org': ['Блок 4'], 'spec': ['Спец 0'], 'stream': [], 'hq': [], 'it': [], 'head': ['n'], 'adg': []}, b['filters']
        assert isinstance(b['ca_size'], int)
        assert 'v3' in (fr.locator('.phead-ttl em.ta').get_attribute('data-tip') or '')
        assert 'v3' in fr.locator('.prb-urow[data-rep="' + REP + '"] .prb-rflag.ta').get_attribute('data-tip')
        out.append('сохранение из вкладки: POST text/plain без своих заголовков, тело по контракту (head, по алфавиту, expected_version 2, uuid, комментарий, ca_size); 200 → «Сохранено как v3», бейдж и пометка v3')
        # 7. Ошибки: сеть, 403, 409 → «Сохранить поверх v5» (тот же request_id) → replay v6.
        own([], org=['Блок 4'], heads='')
        plan.extend([('abort',), (403, {'ok': False, 'error': 'not_owner', 'detail': {'owners': ['own3', 'own21']}}),
                     (409, {'ok': False, 'error': 'version_conflict', 'detail': {'current_version': 5, 'saved_by': 'd.sokolov'}}),
                     (200, {'ok': True, 'replay': True, 'action': 'save', 'dashboard_id': int(REP), 'version': 6, 'saved_by': OWNER, 'saved_at': '2026-11-30T12:05:00Z'})])
        fr.locator('[data-ta-panel=save]').click()
        # сеть закрыта (CSP на бою) → тот же запрос ссылкой через openLink, ссылку можно скопировать
        fr.wait_for_function("document.querySelector('.pa-next-ta-link input')")
        url = fr.evaluate('opened[opened.length-1]')
        assert url.startswith(TA_URL + '?p='), url
        import base64
        b = url.split('?p=')[1]; link_body = json.loads(base64.urlsafe_b64decode(b + '=' * (-len(b) % 4)).decode('utf-8'))
        assert link_body == calls[-1]['body'], (link_body, calls[-1]['body'])
        assert 'Открыли вкладку n8n' in fr.locator('.pa-next-ta').inner_text()
        assert fr.locator('.pa-next-ta-link input').input_value() == url
        fr.locator('[data-ta-panel=copy]').click()
        fr.wait_for_function("document.querySelector('[data-ta-panel=copy]').textContent.indexOf('Скопировано')>=0")
        fr.locator('[data-ta-panel=save]').click(); alert_has('own3, own21')
        fr.locator('[data-ta-panel=save]').click(); alert_has('d.sokolov сохранил v5')
        assert fr.locator('[data-ta-panel=over]').inner_text() == 'Сохранить поверх v5'
        assert applied()['org'] == ['Блок 4'], 'условия не пропали'
        fr.locator('[data-ta-panel=over]').click()
        fr.wait_for_function("document.querySelector('.phead-ttl em.ta')&&(document.querySelector('.phead-ttl em.ta').getAttribute('data-tip')||'').indexOf('v6')>=0")
        ids = {x['body']['request_id'] for x in calls[-4:]}
        assert len(ids) == 1 and calls[-1]['body']['expected_version'] == 5 and calls[-2]['body']['expected_version'] == 3, [x['body']['expected_version'] for x in calls[-4:]]
        out.append('сеть закрыта → тот же запрос ссылкой через openLink (тело в ?p= совпадает), ссылка во вкладке и «Скопировать ссылку»; 403 → владельцы, 409 → «d.sokolov сохранил v5» и «Сохранить поверх v5»; все попытки одного содержимого — один request_id; replay → v6')
        # 8. Снятие (два нажатия) → бейдж и пометка уходят; следующее сохранение ждёт версию снятия.
        fr.locator('[data-ta-panel=drop]').click()
        assert 'Точно снять' in fr.locator('[data-ta-panel=drop]').inner_text()
        plan.append((200, {'ok': True, 'action': 'deactivate', 'dashboard_id': int(REP), 'version': 7, 'saved_by': OWNER, 'saved_at': '2026-11-30T12:10:00Z'}))
        fr.locator('[data-ta-panel=drop]').click()
        fr.wait_for_function("document.querySelectorAll('.phead-ttl em.ta').length===0")
        b = calls[-1]['body']
        assert b['action'] == 'deactivate' and b['expected_version'] == 6 and set(b) == {'action', 'login', 'request_id', 'dashboard_id', 'expected_version'}, b
        assert fr.locator('.prb-urow[data-rep="' + REP + '"] .prb-rflag.ta').count() == 0
        plan.append((200, {'ok': True, 'action': 'save', 'dashboard_id': int(REP), 'version': 8, 'saved_by': OWNER, 'saved_at': '2026-11-30T12:15:00Z'}))
        fr.locator('[data-ta-panel=save]').click()
        fr.wait_for_function("document.querySelector('.pa-next-ta').textContent.indexOf('Сохранено как v8')>=0")
        assert calls[-1]['body']['expected_version'] == 7
        out.append('снятие: два нажатия, тело без filters / ca_size / comment, бейдж и пометка ушли; новое сохранение ждёт версию снятия (7)')
        # 9. Список людей не сохраняется.
        fr.evaluate("(()=>{var s=window.__pvtState.phead;s.draft.people=['u1'];s.draft.peopleMode='login';s.taApi.render();})()")
        fr.locator('[data-caapply]').click(); pump()
        assert fr.locator('[data-ta-panel=save]').is_disabled() and 'Списки людей' in tab().inner_text()
        out.append('со списком людей кнопка выключена с объяснением')
        # 9б. Иконка ссылки: openLink Proteus → отчёт в новой вкладке, строка не выбирается; Alt+клик — копирование.
        sel_before = fr.evaluate("JSON.stringify(window.__paNext.intent.cat && window.__paNext.intent.cat.mask)")
        lnk = fr.locator('.prb-lnkbtn[data-replink="' + PLAIN_REP + '"]').first
        assert 'Открыть отчёт в новой вкладке' in (lnk.get_attribute('data-tip') or '')
        n_open = fr.evaluate('opened.length')
        lnk.click()
        assert fr.evaluate('opened').pop() == '/superset/dashboard/' + PLAIN_REP + '/' and fr.evaluate('opened.length') == n_open + 1, fr.evaluate('opened')
        assert fr.evaluate("JSON.stringify(window.__paNext.intent.cat && window.__paNext.intent.cat.mask)") == sel_before
        fr.locator('.prb-lnkbtn[data-replink="' + PLAIN_REP + '"]').first.click(modifiers=['Alt'])
        assert fr.evaluate('opened.length') == n_open + 1
        out.append('иконка ссылки в каталоге: openLink открывает /superset/dashboard/<id>/ в новой вкладке, выбор не меняется; Alt+клик — копирование')
        assert not errors, errors
        page.close()
        # 10. Не владелец: ЦА отчёта действует, во вкладке — кто владельцы, кнопка выключена, запросов нет.
        page, fr, errors, calls, plan, pump, applied, ca_mask, bar, click_rep = run(browser, 'own99')
        click_rep(REP, settle=True)
        assert ca_mask() == {}
        t = tab()
        assert 'Ты не владелец' in t.inner_text() and 'own3, own21, u393' in t.inner_text() and fr.locator('[data-ta-panel=save]').is_disabled(), t.inner_text()[:600]
        assert fr.locator('[data-ta-panel=drop]').count() == 0
        assert not errors and not calls, (errors, calls)
        out.append('не владелец: видит всех зрителей с подсвеченной ЦА; во вкладке — «Ты не владелец» и список владельцев, кнопка выключена, запросов во флоу нет')
        browser.close()
    for line in out:
        print('PASS:', line)


if __name__ == '__main__':
    main()

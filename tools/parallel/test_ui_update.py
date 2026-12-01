#!/usr/bin/env python3
"""Ежедневная выгрузка витрин (01.12): экран обновления, опрос готовности (токен «probe:»), самовосстановление.

Собранный JS 4 и загрузчики на моках стенда; ответы SQL играет тест (как Proteus после applyCrossFilter).
  python3 tools/parallel/test_ui_update.py
"""
import copy, json
from pathlib import Path
from playwright.sync_api import sync_playwright
from test_ui import scripts as transport_scripts, response_for, VERSION
import test_ui_report_ca as t


def probe_rows(part, token, state, gen='synthetic-run-A'):
    rows = [{'section': 'pa_next_version', 'g': part, 'k': gen, 'parent': state, 'n': 1 if state == 'ready' else 0}]
    rows += [{'section': 'pa_next_request', 'g': g, 'k': token if g == 'head' else '', 'parent': '', 'n': 0} for g in ['head', 'cat', 'one']]
    return rows


def main():
    out = []
    with sync_playwright() as p:
        exe = next((x for x in ['/usr/bin/chromium', '/opt/pw-browsers/chromium'] if Path(x).exists()), None)
        browser = p.chromium.launch(executable_path=exe, headless=True)

        def last_probe(fr):
            m = fr.evaluate('emitted.length?emitted[emitted.length-1]:[]')
            return next((f['value'][0] for f in m if f['column'] == 'pa_next_head_req'), '')

        def answer(page, part, rows):
            page.frame(name=part).evaluate('(payload)=>{data=payload;' + transport_scripts[part] + '}', rows)
            page.wait_for_timeout(120)

        # A. Шапка открылась во время выгрузки (манифест loading): экран обновления, опрос, «Свежие данные готовы».
        def loading_head(rows):
            for r in rows:
                if r['section'] == 'pa_next_version': r['parent'] = 'loading'; r['n'] = 0
            return rows
        page, fr, errors, calls, plan, pump, applied, ca_mask, bar, click_rep = t.run(browser, t.OWNER, scale=2, head_mut=loading_head, wait=False)
        up = fr.locator('.pa-next-update')
        up.wait_for()
        assert 'Идёт ежедневное обновление данных' in up.inner_text() and 'загляни через 25 минут' in up.inner_text()
        assert 'ноутбук' not in fr.locator('.pa-next-shell').inner_text().lower()
        page.screenshot(path='/tmp/pa-next-update-loading.png')
        fr.wait_for_function("emitted.some(m=>m.some(f=>f.column==='pa_next_head_req'&&String(f.value[0]).indexOf('probe:')===0))", timeout=8000)
        tok = last_probe(fr)
        answer(page, 'cat', probe_rows('cat', tok, 'loading'))
        assert 'Идёт ежедневное обновление' in up.inner_text() and 'проверили в' in up.inner_text()
        fr.locator('[data-pa-next-probe]').click()
        tok2 = last_probe(fr)
        assert tok2.startswith('probe:') and tok2 != tok
        answer(page, 'one', probe_rows('one', tok2, 'ready'))
        fr.wait_for_function("document.querySelector('.pa-next-update').textContent.indexOf('Свежие данные готовы')>=0")
        assert 'Cmd+R' in up.inner_text()
        page.screenshot(path='/tmp/pa-next-update-ready.png')
        assert not errors, errors
        out.append('шапка во время выгрузки: экран «Идёт ежедневное обновление данных» (без «ноутбука»), опрос сам через ~4 с токеном probe:, «Проверить сейчас»; готово → «Свежие данные готовы — обнови страницу»')
        page.close()

        # B. Шапка готова, каталог и панель ответили «не готово» → опрос → готово той же загрузки → свежий запрос, отчёт рисуется.
        page, fr, errors, calls, plan, pump, applied, ca_mask, bar, click_rep = t.run(browser, t.OWNER)
        masks = fr.evaluate('window.__paNext.masks')
        for part in ['cat', 'one']:
            rows = response_for(part, masks, 'd')
            for r in rows:
                if r['section'] == 'pa_next_version': r['parent'] = 'loading'; r['n'] = 0
            answer(page, part, rows)
        up = fr.locator('.pa-next-update')
        up.wait_for()
        assert 'сам проверяет готовность и подхватит' in up.inner_text()
        fr.wait_for_function("emitted.some(m=>m.some(f=>f.column==='pa_next_head_req'&&String(f.value[0]).indexOf('probe:')===0))", timeout=8000)
        n0 = fr.evaluate('emitted.length')
        answer(page, 'cat', probe_rows('cat', last_probe(fr), 'ready'))
        fr.wait_for_function("document.querySelectorAll('.pa-next-update').length===0")
        fresh = last_probe(fr)
        assert fr.evaluate('emitted.length') == n0 + 1 and not fresh.startswith('probe:'), fresh
        pump()
        fr.wait_for_selector('.pa-next-ready', timeout=10000)
        assert not errors, errors
        out.append('каталог и панель «не готово» при готовой шапке: экран, опрос, готово той же загрузки → свежий запрос (новый токен мимо кэша) → отчёт сам дорисовался без обновления страницы')
        page.close()

        # C. Каталог из другой загрузки: опрос показывает новую загрузку → шапка устарела → «обнови страницу».
        page, fr, errors, calls, plan, pump, applied, ca_mask, bar, click_rep = t.run(browser, t.OWNER)
        masks = fr.evaluate('window.__paNext.masks')
        rows = response_for('cat', masks, 'd')
        for r in rows:
            if r['section'] == 'pa_next_version': r['k'] = 'synthetic-run-B'
        answer(page, 'cat', rows)
        fr.locator('.pa-next-update').wait_for()
        fr.wait_for_function("emitted.some(m=>m.some(f=>f.column==='pa_next_head_req'&&String(f.value[0]).indexOf('probe:')===0))", timeout=8000)
        answer(page, 'cat', probe_rows('cat', last_probe(fr), 'ready', 'synthetic-run-B'))
        fr.wait_for_function("document.querySelector('.pa-next-update').textContent.indexOf('Свежие данные готовы')>=0")
        assert not errors, errors
        out.append('часть из более новой загрузки: опрос → шапка устарела → «Свежие данные готовы — обнови страницу»')
        browser.close()
    for line in out:
        print('PASS:', line)


if __name__ == '__main__':
    main()

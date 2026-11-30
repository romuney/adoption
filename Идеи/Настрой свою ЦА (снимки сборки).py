#!/usr/bin/env python3
"""Снимки вкладки «Настрой свою ЦА» на собранном JS 4 PA NEXT (моки стенда, webhook перехватывается — боевой n8n не вызывается).

  python3 "Идеи/Настрой свою ЦА (снимки сборки).py"     # после tools/parallel/build_ui.py
"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'tools/parallel'))
import test_ui_report_ca as t   # noqa: E402  (стенд: моки, перехват webhook, выбор отчёта)


def main():
    shots = ['0. ЦА отчёта по умолчанию', '1. Владелец меняет ЦА отчёта', '2. Сохранено', '3. У отчёта ещё нет ЦА',
             '4. Не владелец', '5. Выбрано несколько отчётов']
    with sync_playwright() as p:
        exe = next((x for x in ['/usr/bin/chromium', '/opt/pw-browsers/chromium'] if Path(x).exists()), None)
        browser = p.chromium.launch(executable_path=exe, headless=True)
        for i, name in enumerate(shots):
            page, fr, errors, calls, plan, pump, applied, ca_mask, bar, click_rep = t.run(browser, 'own99' if i == 4 else t.OWNER, scale=2)
            page.set_viewport_size({'width': 1500, 'height': 1100})
            page.locator('iframe[name=report]').evaluate('el=>el.style.height="1090px"')

            def own(spec, rep=t.REP):
                click_rep(rep)
                fr.evaluate("sp=>{var s=window.__pvtState.phead;s.draft.org=['Блок 4'];s.draft.spec=sp;s.draft.heads='n';s.taApi.render();}", spec)
                fr.locator('[data-caapply]').click(); pump()
            if i in (0, 4):
                click_rep(t.REP)
            elif i in (1, 2):
                own(['Спец 0'])
            elif i == 3:
                own(['Спец 0'], t.PLAIN_REP)
            else:
                click_rep(t.REP); click_rep(t.STALE_REP, shift=True)
            fr.locator('.pone-sub-tab[data-view="view:path"]').click(); page.wait_for_timeout(200)
            if i == 2:
                fr.locator('.pa-next-ta-comment').fill('Для аналитиков блока 4')
                plan.append((200, {'ok': True, 'action': 'save', 'dashboard_id': int(t.REP), 'version': 3, 'saved_by': t.OWNER, 'saved_at': '2026-11-30T15:42:00Z', 'ca_size': 123}))
                fr.locator('[data-ta-panel=save]').click()
                fr.wait_for_function("document.querySelector('.pa-next-ta').textContent.indexOf('Сохранено как v3')>=0")
            page.mouse.move(1495, 1095); page.wait_for_timeout(400)
            out = HERE / f'Настрой свою ЦА — {name}.png'
            page.screenshot(path=str(out), clip={'x': 0, 'y': 0, 'width': 1500, 'height': 1100})
            assert not errors, errors
            print('снимок:', out.name)
            page.close()
        browser.close()


if __name__ == '__main__':
    main()

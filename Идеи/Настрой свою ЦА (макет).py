#!/usr/bin/env python3
"""Макет вкладки «Настрой свою ЦА» (на месте «Путь ЦА») на живой сборке PA NEXT (моки стенда).

Отчёт, шапка, каталог и панель — настоящий JS 4; содержимое вкладки — макет до согласования (в бой не идёт).
Снимки — рядом: «Настрой свою ЦА — N. <состояние> (макет).png».

  python3 "Идеи/Настрой свою ЦА (макет).py"
"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'tools/parallel'))
import test_ui_report_ca as t   # noqa: E402  (стенд: моки, перехват webhook, выбор отчёта)

C = dict(act='#245FD4', actInk='#1B4AA8', blueBg='#EAF0FC', ink='#23272e', ink2='#454b55', mut='#8a909c', line='#e7e9ee',
         line2='#eef0f3', warnBg='#fffaf1', warnLine='#f0dcb4', warnTx='#8a5a00', okBg='#e3f6e9', okTx='#0a6b2f')
WRENCH = ('<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
          'stroke-linejoin="round" aria-hidden="true"><path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 '
          '7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"/></svg>')
CSS = f'''
body>.prb-tip,body>.pone-tip,body>.phead-tip{{display:none!important}}
.pa-next-head [data-ta-save],.pa-next-head [data-ta-drop]{{display:none!important}}
.pone-sub-tab.mk-tab{{display:inline-flex;align-items:center;gap:6px;color:{C['act']}}}.pone-sub-tab.mk-tab svg{{flex:0 0 14px}}.pone-sub-tab.mk-tab .pone-tab-t{{color:{C['act']}}}
.pone-sub-tab.mk-tab:not(.active){{box-shadow:inset 0 0 0 1px {C['actLine'] if 'actLine' in C else '#C3D4F5'};border-radius:8px}}
.mk{{font:400 12.5px/1.45 Arial,Helvetica,sans-serif;color:{C['ink2']};padding:4px 2px 12px}}
.mk *{{box-sizing:border-box}}
.mk h3{{margin:0;font:700 16px/1.35 Arial;color:{C['ink']}}}
.mk .sub{{color:{C['mut']};font-size:12px;margin-top:2px}}
.mk-grid{{display:grid;grid-template-columns:minmax(0,1.45fr) minmax(0,1fr);gap:14px;margin-top:14px}}
.mk-card{{border:1px solid {C['line']};border-radius:10px;padding:12px 14px;background:#fff}}
.mk-card+.mk-card{{margin-top:12px}}
.mk-k{{font-size:10.5px;text-transform:uppercase;letter-spacing:.5px;color:{C['mut']};margin-bottom:6px}}
.mk-meta{{display:flex;flex-wrap:wrap;gap:4px 14px;color:{C['ink2']}}}
.mk-meta b{{color:{C['ink']}}}
.mk-chips{{display:flex;flex-wrap:wrap;gap:6px;margin-top:8px}}
.mk-chip{{display:inline-flex;gap:5px;align-items:baseline;border-radius:8px;padding:4px 9px;background:{C['line2']};color:{C['ink']}}}
.mk-chip i{{font-style:normal;color:{C['mut']};font-size:11px}}
.mk-chip.add{{background:{C['okBg']};color:{C['okTx']}}}
.mk-chip.del{{background:#fbecec;color:#a12c2c;text-decoration:line-through}}
.mk-size{{margin-top:10px}} .mk-size b{{font-size:15px;color:{C['ink']}}}
.mk textarea{{width:100%;height:54px;margin-top:10px;border:1px solid {C['line']};border-radius:9px;padding:8px 10px;font:400 12.5px/1.4 Arial;color:{C['ink']};resize:none}}
.mk-act{{display:flex;align-items:center;gap:10px;margin-top:12px;flex-wrap:wrap}}
.mk-btn{{height:34px;border-radius:9px;padding:0 16px;font:400 13px Arial;border:1px solid transparent;background:transparent;color:{C['act']};display:inline-flex;align-items:center;gap:7px}}
.mk-btn.primary{{background:{C['act']};color:#fff}}
.mk-btn[disabled]{{opacity:.45}}
.mk-steps{{margin:0;padding:0;list-style:none;counter-reset:s}}
.mk-steps li{{counter-increment:s;position:relative;padding-left:28px;margin-bottom:10px}}
.mk-steps li:before{{content:counter(s);position:absolute;left:0;top:0;width:19px;height:19px;border-radius:50%;background:{C['blueBg']};color:{C['act']};font:700 11px/19px Arial;text-align:center}}
.mk-steps b{{color:{C['ink']}}}
.mk-note{{border-radius:9px;padding:9px 11px;margin-top:10px;display:flex;gap:8px;align-items:flex-start}}
.mk-note.ok{{background:{C['okBg']};color:{C['okTx']}}}
.mk-note.warn{{background:{C['warnBg']};color:{C['warnTx']};box-shadow:inset 0 0 0 1px {C['warnLine']}}}
.mk-note.info{{background:{C['blueBg']};color:{C['actInk']}}}
.mk-note b{{color:inherit}}
.mk-empty{{border:1px dashed {C['line']};border-radius:10px;padding:28px;text-align:center;color:{C['mut']};margin-top:14px}}
.mk-empty b{{display:block;color:{C['ink']};font-size:14px;margin-bottom:6px}}
'''


def chips(items, cls=''):
    return '<div class="mk-chips">' + ''.join(f'<span class="mk-chip {cls}"><i>{k}</i>{v}</span>' for k, v in items) + '</div>'


def steps(owners, me_owner):
    who = ('<div class="mk-note ok">✓ <span>Ты владелец этого отчёта — сохранение пройдёт.</span></div>' if me_owner else
           f'<div class="mk-note warn">! <span>Ты не владелец — сохранение не пройдёт. Владельцы: <b>{owners}</b>.</span></div>')
    return ('<div class="mk-card"><div class="mk-k">Как это работает</div><ol class="mk-steps">'
            '<li>Выбери в каталоге <b>один отчёт</b>.</li>'
            '<li>В строке <b>«Целевая аудитория»</b> сверху задай условия и нажми <b>«Применить»</b>.</li>'
            '<li>Здесь нажми <b>«Сохранить ЦА отчёта»</b>. Записываем только от владельцев отчёта.</li>'
            '<li>Через <b>30 минут</b> отчёт у всех будет открываться по этой ЦА. Поменять — настрой заново и сохрани ещё раз: действует последняя сохранённая.</li>'
            '</ol>' + who + '</div>')


SAVED = [('УС', 'Блок 4'), ('Специализация', 'Спец 1'), ('Руководители', 'без руководителей')]


def state_html(kind):
    head = ('<h3>Настрой свою ЦА · Отчёт 4</h3><div class="sub">целевая аудитория отчёта: по ней его будут открывать все, '
            'а «Охват ЦА» считать от неё</div>')
    if kind == 'many':
        return ('<div class="mk">' + '<h3>Настрой свою ЦА</h3><div class="sub">целевая аудитория настраивается для каждого отчёта отдельно</div>'
                '<div class="mk-empty"><b>Выбери в каталоге один отчёт</b>Сейчас выбрано 2. Одну ЦА для нескольких отчётов сохрани по очереди: '
                'выбери отчёт → «Сохранить ЦА отчёта» → следующий.</div></div>')
    now = ('<div class="mk-card"><div class="mk-k">Сейчас у отчёта</div>'
           '<div class="mk-meta"><span><b>v2</b></span><span>сохранил <b>a.petrova</b></span><span>30.11.2026 10:00</span><span>12 человек</span></div>'
           + chips(SAVED) + '<div class="sub" style="margin-top:8px">«Для аналитиков»</div></div>')
    if kind == 'new':
        now = ('<div class="mk-card"><div class="mk-k">Сейчас у отчёта</div><div>Своей ЦА ещё нет — отчёт открывается <b>по правам доступа</b>.</div></div>')
    new_items = SAVED[:1] + [('Специализация', 'Спец 0')] + SAVED[2:]
    if kind == 'new':
        new_chips = chips(new_items)
        diff = ''
    else:
        new_chips = chips(new_items)
        diff = ('<div class="mk-k" style="margin-top:10px">Что поменяется</div><div class="mk-chips">'
                '<span class="mk-chip add"><i>Специализация</i>+ Спец 0</span><span class="mk-chip del"><i>Специализация</i>Спец 1</span></div>')
    owner = kind != 'stranger'
    btns = ('<div class="mk-act"><button class="mk-btn primary"' + ('' if owner else ' disabled') + '>' + WRENCH + 'Сохранить ЦА отчёта</button>'
            + ('' if kind == 'new' else '<button class="mk-btn"' + ('' if owner else ' disabled') + '>Снять ЦА</button>') + '</div>')
    form = ('<div class="mk-card"><div class="mk-k">Сохраним — условия из строки «Целевая аудитория»</div>' + new_chips +
            '<div class="mk-size">в ЦА <b>1 240</b> человек</div>' + diff +
            '<textarea placeholder="Для кого отчёт (необязательно)">Для аналитиков блока 4</textarea>' + btns + '</div>')
    if kind == 'done':
        now = ('<div class="mk-card"><div class="mk-k">Сейчас у отчёта</div>'
               '<div class="mk-meta"><span><b>v3</b></span><span>сохранил <b>own3</b></span><span>30.11.2026 15:42</span><span>1 240 человек</span></div>'
               + chips(new_items) + '<div class="sub" style="margin-top:8px">«Для аналитиков блока 4»</div>'
               '<div class="mk-note ok">✓ <span><b>Сохранено как v3.</b> У всех появится в течение 30 минут — до этого отчёт открывается по прежней ЦА (v2).</span></div></div>')
        form = ''
    return ('<div class="mk">' + head + '<div class="mk-grid"><div>' + now + form + '</div><div>' +
            steps('own3, own21, u393', owner) + '</div></div></div>')


def mock_tab(fr, kind):
    fr.evaluate('''([css, html, wrench]) => {
      var st = document.getElementById('mk-css'); if (!st) { st = document.createElement('style'); st.id = 'mk-css'; document.head.appendChild(st); }
      st.textContent = css;
      var tabs = document.querySelectorAll('.pone-sub-tab');
      tabs.forEach(function (b) { b.classList.remove('active'); b.setAttribute('aria-selected', 'false'); });
      var tab = document.querySelector('.pone-sub-tab[data-view="view:path"]');
      tab.classList.add('active', 'mk-tab'); tab.setAttribute('aria-selected', 'true');
      var tt = tab.querySelector('.pone-tab-t'); tt.textContent = 'Настрой свою ЦА'; tt.setAttribute('data-t', 'Настрой свою ЦА');
      if (!tab.querySelector('svg')) tab.insertAdjacentHTML('afterbegin', wrench);
      document.querySelector('.pone-panel').innerHTML = html;
    }''', [CSS, state_html(kind), WRENCH])


def main():
    shots = [('1. Владелец меняет ЦА отчёта', t.OWNER, 'change'), ('2. Владелец, у отчёта ещё нет ЦА', t.OWNER, 'new'),
             ('3. Сохранено', t.OWNER, 'done'), ('4. Не владелец', 'own99', 'stranger'), ('5. Выбрано несколько отчётов', t.OWNER, 'many')]
    with sync_playwright() as p:
        exe = next((x for x in ['/usr/bin/chromium', '/opt/pw-browsers/chromium'] if Path(x).exists()), None)
        browser = p.chromium.launch(executable_path=exe, headless=True)
        for name, me, kind in shots:
            page, fr, errors, calls, plan, pump, applied, ca_mask, bar, click_rep = t.run(browser, me, scale=2)
            if kind == 'new':
                click_rep(t.PLAIN_REP)
                fr.evaluate("(()=>{var s=window.__pvtState.phead;s.draft.org=['Блок 4'];s.draft.spec=['Спец 0'];s.draft.heads='n';s.applied=JSON.parse(JSON.stringify(s.draft));s.taApi.render();})()")
            elif kind == 'many':
                click_rep(t.REP); click_rep(t.STALE_REP, shift=True)
            else:
                click_rep(t.REP)
                if kind in ('change', 'stranger', 'done'):
                    fr.evaluate("(()=>{var s=window.__pvtState.phead;s.draft.spec=['Спец 0'];s.applied=JSON.parse(JSON.stringify(s.draft));s.taApi.render();})()")
                if kind == 'done':
                    fr.evaluate("(()=>{var s=window.__pvtState.phead;s.ta.local['4']={id:'4',v:3,c:JSON.parse(JSON.stringify(s.applied)),by:'own3',at:'2026-11-30 15:42',size:1240,comment:'Для аналитиков блока 4',stale:[],local:true};s.ta.auto='4';s.ta.manual=false;s.taApi.render();window.__paNext.taRerenderCat();})()")
            mock_tab(fr, kind)
            page.set_viewport_size({'width': 1500, 'height': 1240})
            page.locator('iframe[name=report]').evaluate('el=>el.style.height="1220px"')
            page.mouse.move(1490, 1230)
            page.wait_for_timeout(400)
            out = HERE / f'Настрой свою ЦА — {name} (макет).png'
            page.screenshot(path=str(out), clip={'x': 0, 'y': 0, 'width': 1500, 'height': 1230})
            assert not errors, errors
            print('снимок:', out.name)
            page.close()
        browser.close()


if __name__ == '__main__':
    main()

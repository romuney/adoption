"""Сохранённая ЦА отчёта (custom CA): крючки в рендереры шапки и каталога PA NEXT.

Шапка — модуль src/report-ca.js (секция ta, подстановка при выборе одного отчёта, бейдж «ЦА отчёта · vN», кнопки
владельца, окно сохранения / снятия, POST во флоу n8n pa_next_ta_save). Каталог — пометка «ЦА» у отчёта и модель
(логин и владельцы) для шапки. Прод-файлы Виджеты/*.chart.js и формулы чисел не меняются: только разметка и связки.
"""

# Боевой webhook флоу pa_next_ta_save (задание фронтендеру 30.11.2026, §2). Пишет сразу в боевой журнал DLH.
TA_URL = 'https://n8n.t-tech.team/webhook/proteus/ta'

C_WRENCH = "url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z'/%3E%3C/svg%3E\")"

CSS = (
    '.pa-next-head .phead-ttl b em.ta{color:#0a6b2f;background:#e3f6e9}'
    '.pa-next-head .phead-ttl b em.ta.warn{color:#8a5a00;background:#fffaf1;box-shadow:inset 0 0 0 1px #f0dcb4}'
    '.pa-next-cat .prb-rflag.ta{background:#e3f6e9;color:#0a6b2f}'
    '.pa-next-cat td.pa-next-cov-ok{color:#0a6b2f;font-weight:700;white-space:nowrap}.pa-next-cat .pa-next-cov-chk{font-style:normal;font-size:10px;margin-right:3px}'
    '.pa-next-cat td.pa-next-cov-acc{color:#a0a6b1}'
    '.pa-next-cat .prb-rflag.ta.warn{background:#fffaf1;color:#8a5a00}'
    # вкладка «Настрой свою ЦА»: гаечный ключ и синий цвет — здесь можно что-то сделать
    '.pa-next-one .pone-sub-tab[data-view="view:path"]{display:inline-flex;align-items:center;gap:6px}'
    '.pa-next-one .pone-sub-tab[data-view="view:path"]:not(.active){color:#245FD4;box-shadow:inset 0 0 0 1px #C3D4F5}'
    '.pa-next-one .pone-sub-tab[data-view="view:path"]::before{content:"";flex:0 0 13px;width:13px;height:13px;background:currentColor;'
    '-webkit-mask:' + C_WRENCH + ' center/contain no-repeat;mask:' + C_WRENCH + ' center/contain no-repeat}'
    # блок настройки над воронкой
    '.pa-next-one .pa-next-ta-col{display:flex;flex-direction:column;gap:12px;flex:0 0 auto;min-width:0}'
    '.pa-next-ta{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:12px;font:400 12.5px/1.45 Arial,Helvetica,sans-serif;color:#454b55}'
    '.pa-next-ta-main{display:flex;flex-direction:column;gap:12px;min-width:0}'
    '.pa-next-ta-card{border:1px solid #e7e9ee;border-radius:10px;padding:10px 14px;background:#fff;min-width:0}'
    '.pa-next-ta-empty b{display:block;color:#23272e;font-size:13px;margin-bottom:4px}'
    '.pa-next-ta-k{font-size:10.5px;text-transform:uppercase;letter-spacing:.5px;color:#8a909c;margin:0 0 6px}'
    '.pa-next-ta-chips+.pa-next-ta-k,.pa-next-ta-size+.pa-next-ta-k{margin-top:8px}'
    '.pa-next-ta-meta{display:flex;flex-wrap:wrap;gap:2px 12px}.pa-next-ta-meta b{color:#23272e}'
    '.pa-next-ta-chips{display:flex;flex-wrap:wrap;gap:6px;margin-top:6px}'
    '.pa-next-ta-chip{display:inline-flex;gap:5px;align-items:baseline;border-radius:8px;padding:3px 8px;background:#eef0f3;color:#23272e}'
    '.pa-next-ta-chip i{font-style:normal;color:#8a909c;font-size:11px}'
    '.pa-next-ta-chip.add{background:#e3f6e9;color:#0a6b2f}.pa-next-ta-chip.del{background:#fbecec;color:#a12c2c;text-decoration:line-through}'
    '.pa-next-ta-sub{color:#8a909c;margin-top:6px}.pa-next-ta-size{margin-top:8px}.pa-next-ta-size b{color:#23272e;font-size:14px}'
    '.pa-next-ta-comment{display:block;width:100%;box-sizing:border-box;margin-top:10px;height:32px;border:1px solid #e7e9ee;border-radius:9px;padding:0 10px;font:400 12.5px Arial,Helvetica,sans-serif;color:#23272e}'
    '.pa-next-ta-act{display:flex;align-items:center;flex-wrap:wrap;gap:8px;margin-top:10px}'
    '.pa-next-ta-btn{display:inline-flex;align-items:center;gap:7px;height:32px;border-radius:9px;padding:0 14px;font:400 12.5px Arial,Helvetica,sans-serif;border:1px solid transparent;background:transparent;color:#245FD4;cursor:pointer}'
    '.pa-next-ta-btn.primary{background:#245FD4;color:#fff}.pa-next-ta-btn.primary:hover{background:#1B4AA8}.pa-next-ta-btn[disabled]{opacity:.45;cursor:default}'
    '.pa-next-ta-status{color:#8a909c;margin-top:4px;min-height:0}.pa-next-ta-err{color:#a12c2c;margin-top:6px;overflow-wrap:anywhere}'
    '.pa-next-ta-steps{margin:0;padding:0;list-style:none;counter-reset:s}'
    '.pa-next-ta-steps li{counter-increment:s;position:relative;padding-left:26px;margin-bottom:7px}'
    '.pa-next-ta-steps li::before{content:counter(s);position:absolute;left:0;top:0;width:18px;height:18px;border-radius:50%;background:#EAF0FC;color:#245FD4;font:700 11px/18px Arial;text-align:center}'
    '.pa-next-ta-steps b,.pa-next-ta-note b{color:inherit;font-weight:700}.pa-next-ta-steps b{color:#23272e}'
    '.pa-next-ta-note{border-radius:9px;padding:7px 10px;margin-top:8px}'
    '.pa-next-ta-note.info{background:#EAF0FC;color:#1B4AA8}'
    '.pa-next-ta-link{display:flex;gap:8px;margin-top:8px}.pa-next-ta-link input{flex:1 1 auto;min-width:0;height:32px;border:1px solid #e7e9ee;border-radius:9px;padding:0 10px;font:400 11.5px Arial,Helvetica,sans-serif;color:#454b55;background:#f6f7f9}'
    '.pa-next-ta-note.ok{background:#e3f6e9;color:#0a6b2f}.pa-next-ta-note.warn{background:#fffaf1;color:#8a5a00;box-shadow:inset 0 0 0 1px #f0dcb4}'
    '.pa-next-one .pa-next-ta :is(button,input):focus-visible{outline:2px solid #245FD4;outline-offset:2px}'
    # широкая панель (≥ 1280 px): колонка «блок настройки + карточка ЦА» слева от воронки
    '@container pa-next-one (min-width:1280px){.pa-next-one .pone-panel-b.path-wrap>.pa-next-ta-col{flex:0 0 clamp(420px,36%,600px)}'
    '.pa-next-one .pa-next-ta-col>.pone-scopebar{grid-template-columns:minmax(0,1fr)}}'
)

COV_CELL = r'''function taCustom() {
  var f = (MODEL.stateJ && MODEL.stateJ.flt) || {};
  return ['ca_org_f', 'ca_spec_f', 'ca_stream_f', 'ca_hq_f', 'ca_it_f', 'ca_head_f', 'ca_adg_f', 'ca_login_f', 'ca_master_f'].some(function (k) {
    var v = f[k]; return !!v && (typeof v === 'string' ? v !== '' : v.length > 0);
  });
}
function covCellHtml(x) {
  if (x.cov == null || x.k.ca_wide) return '<td><span class="mut">—</span></td>';
  var v = pct(x.cov, x.cov < 10 ? 1 : 0);
  if (taCustom()) return '<td>' + v + '</td>';
  var ti = window.__paNext && window.__paNext.taInfo ? window.__paNext.taInfo(x.id) : null;
  if (ti && ti.server) return '<td class="pa-next-cov-ok"' + tip({ title: 'ЦА подтверждена владельцем · v' + ti.v, text: ti.conds || '', rows: [{ label: 'Охват', value: v }, { label: 'Утвердил', value: ti.by || '—' }],
    note: 'Процент — от ЦА, которую задал владелец отчёта: на него можно опираться и сравнивать с другими отчётами.' }) + '><i class="pa-next-cov-chk" aria-label="подтверждена владельцем">✓</i>' + v + '</td>';
  return '<td class="pa-next-cov-acc"' + tip({ title: 'ЦА по правам доступа', text: 'Владелец не подтвердил ЦА отчёта — процент от всех, у кого есть доступ. Для решений ориентируйся на проценты с ✓.' }) + '>' + v + '</td>';
}
'''

CAT_FLAG = r'''function taFlag(id) {
  var info = window.__paNext && window.__paNext.taInfo ? window.__paNext.taInfo(id) : null;
  if (!info) return '';
  var note = info.local ? 'Сохранено сейчас — у остальных появится в течение 30 минут.' : '';
  if (info.stale.length) note = 'Этих значений больше нет в структуре: ' + info.stale.slice(0, 5).join(', ') + '. Владельцу стоит пересохранить ЦА.';
  return '<i class="' + CFG.ns + '-rflag ta' + (info.stale.length ? ' warn' : '') + '"' +
    tip({ title: 'ЦА отчёта · v' + info.v, text: info.comment ? '«' + info.comment + '»' : 'Выбери отчёт — строка «Целевая аудитория» подставит его ЦА.',
      rows: [{ label: 'Сохранил', value: info.by || '—' }, { label: 'Когда', value: info.at || '—' }], note: note }) + '>ЦА</i>';
}
'''


def _replace(source, old, new, what):
    assert source.count(old) == 1, ('report CA hook changed', what)
    return source.replace(old, new)


def augment_report_ca_head(source, module_text):
    """шапка: модуль + связки (после augment_head — списки людей уже встроены)"""
    s = _replace(source, 'function orgShort(path)', module_text.replace('__TA_URL__', TA_URL) + '\nfunction orgShort(path)', 'module')
    s = _replace(s, '    function onClick(e) {\n',
                 '    state.taApi = { render: render, emit: emit, openDd: openDd, overlay: overlay };\n    taBind();\n    function onClick(e) {\n', 'api')
    # В фильтры уходит действующая ЦА: свои условия строки, иначе ЦА выбранного отчёта (пилюли строки — только свои).
    s = _replace(s, '    function fullMask() { return stripMask(state).concat(maskOf(state.applied)); }',
                 '    function fullMask() { var m = taEffMask(); taState().sent = JSON.stringify(m); return stripMask(state).concat(m); }', 'mask')
    s = _replace(s, "      paOut('ca', 'aud', CFG.paCols, maskOf(state.applied));", "      paOut('ca', 'aud', CFG.paCols, taEffMask());", 'ca key')
    old = "  var st = pend ? '<em class=\"pend\">не применено</em>' : '<em' + (caAttrsOn(a) ? ' class=\"cond\">по условиям' : '>по правам доступа') + '</em>';"
    s = _replace(s, old, "  var st = taStatus(pend, a) || (" + old[len('  var st = '):-1] + ");", 'status')
    s = _replace(s, ": 'сотрудников <b>' + nf(MODEL.staff) + '</b>') + '</span>');", ": (taCntHtml() || 'сотрудников <b>' + nf(MODEL.staff) + '</b>')) + '</span>');", 'count')
    return s


def augment_report_ca_one(source, module_text=None):
    """панель: вкладка «Путь ЦА» → «Настрой свою ЦА»: блок настройки (шапка, window.__paNext.taPanelHtml) над воронкой;
    02.12 — разбивка «Динамики» по новизне / по ЦА, карточка сохранённой ЦА (модуль src/report-ca-panel.js)"""
    assert source.count("'Путь ЦА'") == 3, 'path tab labels changed'
    s = source.replace("'Путь ЦА'", "'Настрой свою ЦА'")
    s = _replace(s, "function pathHtml() {\n  return caCardHtml() + '<div class=\"' + CFG.ns + '-fn-box\">' + funnelHtml() + '</div>';\n}",
                 "function pathHtml() {\n  var ta = window.__paNext && window.__paNext.taPanelHtml ? window.__paNext.taPanelHtml() : '';\n"
                 "  return '<div class=\"pa-next-ta-col\">' + ta + caCardHtml() + '</div><div class=\"' + CFG.ns + '-fn-box\">' + funnelHtml() + '</div>';\n}", 'path body')
    if module_text is None:
        return s
    s = _replace(s, 'function usersChartSvg(ts, grain, zw) {\n  var C = CFG.colors, n = ts.length;',
                 module_text + '\nfunction usersChartSvg(ts, grain, zw) {\n  if (dynSplit() === \'ca\') ts = taSplitTs(ts);\n  var C = CFG.colors, n = ts.length;', 'users chart')
    s = _replace(s, 'function stackAct(p) {\n', 'function stackAct(p) {\n  if (p.__ca) return taStack(p);\n', 'stack')
    s = _replace(s, '    var segs = p.nohist ? ', '    var segs = p.__ca ? taSegs(p, topU, pH) : p.nohist ? ', 'segments')
    s = _replace(s, 'bk.push({ k: p.k, u: p.users, nu: p.new_u, re: p.react_u, rt: p.ret, v: p.views, nh: p.nohist ? 1 : 0 });',
                 'bk.push({ k: p.k, u: p.users, nu: p.new_u, re: p.react_u, rt: p.ret, v: p.views, nh: p.nohist ? 1 : 0, ca: p.__ca ? p.ca_u : null, ou: p.__ca ? p.out_u : null });', 'bar data')
    s = _replace(s, "  var rows = [{ label: 'Всего', value: nf(bk.u) }];\n  if (bk.nh)",
                 "  if (bk.ca != null) {\n    var oc = state.legendOffCa || {}, rc = [{ label: 'Всего', value: nf(bk.u) }];\n"
                 "    if (!oc.ca) rc.push({ label: 'Из ЦА', value: nf(bk.ca) + ' · ' + pct(bk.u ? bk.ca / bk.u * 100 : 0, 0), color: TA_COL.ca });\n"
                 "    if (!oc.out) rc.push({ label: 'Вне ЦА', value: nf(bk.ou), color: TA_COL.out });\n    return tipHtml({ title: bt, rows: rc });\n  }\n"
                 "  var rows = [{ label: 'Всего', value: nf(bk.u) }];\n  if (bk.nh)", 'bar tip')
    s = _replace(s, "  var C = CFG.colors, off = state.legendOff;\n  var newLabel = o.newLabel || 'Новые';",
                 "  var SPL = dynSplit(), TOG = taSplitOk() ? taSplitTog(SPL) : '';\n"
                 "  if (SPL === 'ca') return '<div class=\"' + CFG.ns + '-legend\" role=\"group\" aria-label=\"Из ЦА и вне ЦА\">' + TOG + taLegendCa(taSplitTs(ts)) + '</div>';\n"
                 "  var C = CFG.colors, off = state.legendOff;\n  var newLabel = o.newLabel || 'Новые';", 'legend split')
    s = _replace(s, "  var h = '<div class=\"' + CFG.ns + '-legend\" role=\"group\" aria-label=\"Ступени стека\">';",
                 "  var h = '<div class=\"' + CFG.ns + '-legend\" role=\"group\" aria-label=\"Ступени стека\">' + TOG;", 'legend toggle')
    s = _replace(s, "      var legBtn = trigger(e.target, 'data-leg');\n",
                 "      var dsp = trigger(e.target, 'data-dsplit');\n"
                 "      if (dsp) { state.dynSplitPick = { key: taArea().key, v: dsp.getAttribute('data-dsplit') }; render(); return; }\n"
                 "      var lca = trigger(e.target, 'data-legca');\n"
                 "      if (lca) { var lk2 = lca.getAttribute('data-legca'), oc2 = state.legendOffCa || (state.legendOffCa = {}); if (oc2[lk2] || !oc2[lk2 === 'ca' ? 'out' : 'ca']) oc2[lk2] = !oc2[lk2]; render(); return; }\n"
                 "      var legBtn = trigger(e.target, 'data-leg');\n", 'split click')
    s = _replace(s, "function caCardHtml() {\n", "function caCardHtml() {\n  var taC = taCard();\n  if (taC) return taC;\n", 'ca card')
    s = _replace(s, "note: cond ? 'По условиям' : 'Как роздан доступ' }", "note: cond ? 'По условиям' : (taArea().saved.length ? 'ЦА, подтверждённая владельцем отчёта' : 'Как роздан доступ') }", 'funnel note')
    return s


def augment_report_ca_cat(source):
    """каталог: модель для шапки (логин, владельцы) и пометка «ЦА» у отчёта"""
    s = _replace(source, '  __S.MODEL = fresh;\n  return fresh;\n})();\n',
                 '  __S.MODEL = fresh;\n  return fresh;\n})();\n'
                 "if (window.__paNext) { window.__paNext.taCat = { me: MODEL.me || '', meta: MODEL.meta || {} }; if (window.__paNext.taNotify) setTimeout(window.__paNext.taNotify, 0); }\n",
                 'catalogue model')
    s = _replace(s, 'function ownersHtml(m) {', CAT_FLAG + 'function ownersHtml(m) {', 'flag function')
    # Колонка «ЦА» (02.12): процент по ЦА, подтверждённой владельцем (выгружена в pa_next_ta), — с галочкой; по правам —
    # бледнее и с подсказкой. При своих условиях строки процент — по ним, пометки нет.
    s = _replace(s, "function covCellHtml(x) {\n  if (x.cov == null || x.k.ca_wide) return '<td><span class=\"mut\">—</span></td>';\n  return '<td>' + pct(x.cov, x.cov < 10 ? 1 : 0) + '</td>';\n}",
                 COV_CELL, 'coverage cell')
    s = _replace(s, "text: 'Доля целевой аудитории отчёта, открывавшая его за период.', note: '«—» — доступ почти у всей компании или прав нет.' }",
                 "text: 'Доля целевой аудитории отчёта, открывавшая его за период. ✓ — по ЦА, которую подтвердил владелец отчёта: на эти проценты можно опираться и сравнивать отчёты. Бледные — по правам доступа.', note: '«—» — доступ почти у всей компании или прав нет.' }",
                 'coverage header')
    # Иконка ссылки у отчёта (02.12): открыть отчёт в новой вкладке через openLink Proteus; Alt+клик или нет openLink —
    # прежнее копирование адреса. Относительный путь Proteus разрешает к своему адресу (разрешённый домен).
    s = _replace(s, "function linkTip(id) { return { text: 'Скопировать ссылку на отчёт', rows: [{ label: 'ID отчёта', value: String(id) }] }; }",
                 "function linkTip(id) { var op = !!(window.__paNext && window.__paNext.openLink); return { text: op ? 'Открыть отчёт в новой вкладке' : 'Скопировать ссылку на отчёт', rows: [{ label: 'ID отчёта', value: String(id) }], note: op ? 'Alt+клик — скопировать ссылку' : null }; }",
                 'link tip')
    s = _replace(s, 'aria-label="Скопировать ссылку на отчёт"', 'aria-label="Открыть отчёт в новой вкладке"', 'link label')
    s = _replace(s, "        var url = dashUrl(lnk.getAttribute('data-replink'));\n",
                 "        var url = dashUrl(lnk.getAttribute('data-replink'));\n"
                 "        if (!e.altKey && window.__paNext && window.__paNext.openLink) {\n"
                 "          try { window.__paNext.openLink(CFG.dashPath + lnk.getAttribute('data-replink') + '/'); return; } catch (ignore) { /* дальше — копирование */ }\n"
                 "        }\n", 'link open')
    s = _replace(s, "          (isFresh(x.m.created_dt) ? '<i class=\"' + CFG.ns + '-rflag new\"",
                 "          taFlag(x.id) + (isFresh(x.m.created_dt) ? '<i class=\"' + CFG.ns + '-rflag new\"", 'flag')
    return s

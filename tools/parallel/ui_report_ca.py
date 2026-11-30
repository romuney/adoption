"""Сохранённая ЦА отчёта (custom CA): крючки в рендереры шапки и каталога PA NEXT.

Шапка — модуль src/report-ca.js (секция ta, подстановка при выборе одного отчёта, бейдж «ЦА отчёта · vN», кнопки
владельца, окно сохранения / снятия, POST во флоу n8n pa_next_ta_save). Каталог — пометка «ЦА» у отчёта и модель
(логин и владельцы) для шапки. Прод-файлы Виджеты/*.chart.js и формулы чисел не меняются: только разметка и связки.
"""

# Боевой webhook флоу pa_next_ta_save (задание фронтендеру 30.11.2026, §2). Пишет сразу в боевой журнал DLH.
TA_URL = 'https://n8n.t-tech.team/webhook/proteus/ta'

CSS = (
    '.pa-next-head .phead-ttl b em.ta{color:#0a6b2f;background:#e3f6e9}'
    '.pa-next-head .phead-ttl b em.ta.warn{color:#8a5a00;background:#fffaf1;box-shadow:inset 0 0 0 1px #f0dcb4}'
    '.pa-next-head .phead-ta{display:flex;align-items:center;flex-wrap:wrap;gap:6px;flex:0 1 auto;min-width:0;font-size:11.5px;color:#454b55}'
    '.pa-next-head .phead-ta-diff{color:#8a5a00;background:#fffaf1;box-shadow:inset 0 0 0 1px #f0dcb4;border-radius:999px;padding:2px 8px;white-space:nowrap}'
    '.pa-next-head .phead-ta-hint,.pa-next-head .phead-ta-note{color:#8a909c;line-height:1.3}'
    '.pa-next-head .phead-ta .phead-btn[aria-disabled=true]{opacity:.45;cursor:default}'
    '.pa-next-cat .prb-rflag.ta{background:#e3f6e9;color:#0a6b2f}'
    '.pa-next-cat .prb-rflag.ta.warn{background:#fffaf1;color:#8a5a00}'
)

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
                 '    state.taApi = { render: render, emit: emit, openDd: openDd, overlay: overlay };\n    taBind();\n'
                 '    function onClick(e) {\n      if (taClick(e, trigger)) return;\n', 'click')
    s = _replace(s, "      if (trigger(e.target, 'data-caapply')) {\n",
                 "      if (trigger(e.target, 'data-caapply')) {\n        taManual('apply', d);\n", 'apply')
    s = _replace(s, "      if (trigger(e.target, 'data-careset')) {\n",
                 "      if (trigger(e.target, 'data-careset')) {\n        taManual('reset', d);\n", 'reset')
    old = "  var st = pend ? '<em class=\"pend\">не применено</em>' : '<em' + (caAttrsOn(a) ? ' class=\"cond\">по условиям' : '>по правам доступа') + '</em>';"
    s = _replace(s, old, "  var st = taStatus(pend, a) || (" + old[len('  var st = '):-1] + ");", 'status')
    hook = "<span>настройка для углублённого анализа: кого из сотрудников с AD-логином считаем аудиторией отчётов</span></div>');\n"
    s = _replace(s, hook, hook + "  h.push(taBarHtml(d, a, pend));\n", 'bar')
    return s


def augment_report_ca_cat(source):
    """каталог: модель для шапки (логин, владельцы) и пометка «ЦА» у отчёта"""
    s = _replace(source, '  __S.MODEL = fresh;\n  return fresh;\n})();\n',
                 '  __S.MODEL = fresh;\n  return fresh;\n})();\n'
                 "if (window.__paNext) { window.__paNext.taCat = { me: MODEL.me || '', meta: MODEL.meta || {} }; if (window.__paNext.taNotify) setTimeout(window.__paNext.taNotify, 0); }\n",
                 'catalogue model')
    s = _replace(s, 'function ownersHtml(m) {', CAT_FLAG + 'function ownersHtml(m) {', 'flag function')
    s = _replace(s, "          (isFresh(x.m.created_dt) ? '<i class=\"' + CFG.ns + '-rflag new\"",
                 "          taFlag(x.id) + (isFresh(x.m.created_dt) ? '<i class=\"' + CFG.ns + '-rflag new\"", 'flag')
    return s

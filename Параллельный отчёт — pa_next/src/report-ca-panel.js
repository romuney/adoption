// Сохранённая ЦА отчёта в панели (02.12). Встраивается в рендерер панели сборкой tools/parallel/ui_report_ca.py.
// ЦА отчёта подсвечивает, а не фильтрует: SQL уже считает «в ЦА» по её составу (pa_next_ta_member). Здесь — разбивка
// «Динамики» «по новизне / по ЦА» (у области с сохранённой ЦА по умолчанию «по ЦА»), карточка ЦА и подпись воронки.
var TA_COL = { ca: '#245FD4', out: '#C4D5F6' };
// Отчёты области с ЦА, подтверждённой владельцем (выгружена в ClickHouse — по ней и посчитаны числа).
function taArea() {
  var S = window.__paNext || {}, it = S.intent && S.intent.cat, m = {};
  ((it && it.mask) || []).forEach(function (f) { m[f.column] = (f.value || []).map(String); });
  var ids = ((m.mode_param || [])[0] || 'report') === 'report' ? (m.sel_f || []) : [];
  var saved = [];
  ids.forEach(function (id) { var t = S.taInfo ? S.taInfo(id) : null; if (t && t.server) saved.push({ id: id, t: t }); });
  return { ids: ids, saved: saved, key: JSON.stringify(ids) };
}
function taSplitOk() {
  if (dynPeopleOn() || MODEL.preview) return false;
  var t = caTotals();
  return t.ca > 0 && !wide();
}
function dynSplit() {
  if (!taSplitOk()) return 'nov';
  var a = taArea(), pick = state.dynSplitPick;
  if (pick && pick.key === a.key) return pick.v;
  return a.saved.length && caModeNow() !== 'cond' ? 'ca' : 'nov';
}
// Ряд «по ЦА»: из ЦА — люди ЦА, заходившие в шаге (тот же caSeries, что «Охват ЦА»), вне ЦА — остальные пользователи шага.
function taSplitTs(ts) {
  var byK = {};
  caSeries().forEach(function (x) { byK[x.k] = x.users; });
  return ts.map(function (p) {
    var cu = Math.min(p.users, byK[p.k] || 0);
    return { k: p.k, users: p.users, views: p.views, new_u: 0, react_u: 0, ret: 0, nohist: false, __ca: true, ca_u: cu, out_u: Math.max(0, p.users - cu) };
  });
}
function taStack(p) { var o = state.legendOffCa || {}; return (o.ca ? 0 : p.ca_u) + (o.out ? 0 : p.out_u); }
function taSegs(p, topU, pH) {
  var o = state.legendOffCa || {};
  return [{ h: o.ca ? 0 : (p.ca_u / topU) * pH, c: TA_COL.ca }, { h: o.out ? 0 : (p.out_u / topU) * pH, c: TA_COL.out }];
}
function taSplitTog(v) {
  var N = CFG.ns, b = function (k, l, t) {
    return '<button class="' + N + '-sub-tab' + (v === k ? ' active' : '') + '" role="tab" aria-selected="' + (v === k) + '" data-dsplit="' + k + '" type="button"' +
      tip({ title: l, text: t }) + '><span class="' + N + '-tab-t" data-t="' + l + '">' + l + '</span></button>';
  };
  return '<div class="' + N + '-sub-tabs tiny pa-next-dsplit" role="tablist" aria-label="Разбивка столбиков">' +
    b('nov', 'По новизне', 'Новые, вернувшиеся и продолжающие.') + b('ca', 'По ЦА', 'Из целевой аудитории и вне неё.') + '</div>';
}
function taLegendCa(ts) {
  var N = CFG.ns, o = state.legendOffCa || {}, u = 0, c = 0, i;
  for (i = 0; i < ts.length; i++) { u += ts[i].users; c += Math.min(ts[i].users, ts[i].ca_u || 0); }
  var a = taArea(), src = a.saved.length ? (a.saved.length === a.ids.length ? 'ЦА, подтверждённая владельцем' : 'у ' + a.saved.length + ' из ' + a.ids.length + ' отчётов — ЦА владельца, у остальных — по правам')
    : (caModeNow() === 'cond' ? 'ЦА по условиям строки' : 'ЦА по правам доступа');
  var leg = [{ k: 'ca', l: 'Из ЦА', t: 'Люди целевой аудитории, заходившие в этом шаге (' + src + ').' }, { k: 'out', l: 'Вне ЦА', t: 'Остальные пользователи шага.' }];
  var h = '';
  for (i = 0; i < leg.length; i++) {
    h += '<button class="' + N + '-leg' + (o[leg[i].k] ? ' off' : '') + '" data-legca="' + leg[i].k + '" type="button"' +
      tip({ title: leg[i].l, text: leg[i].t, note: o[leg[i].k] ? 'Клик — вернуть на график' : 'Клик — убрать с графика' }) + '><i style="background:' + TA_COL[leg[i].k] + '"></i>' + leg[i].l + '</button>';
  }
  return h + (u ? '<span class="' + N + '-leg pa-next-dsplit-share"' + tip({ title: 'Доля ЦА в столбиках', text: 'Сумма по шагам: сколько посещений шагов приходится на людей ЦА (' + src + ').' }) + '>ЦА — <b>' + pct(c / u * 100, 0) + '</b></span>' : '');
}
// Карточка ЦА вкладки «Настрой свою ЦА» и «Путь ЦА», когда ЦА области — сохранённая владельцем (без своих условий строки).
function taCard() {
  if (caModeNow() === 'cond') return '';
  var a = taArea();
  if (!a.saved.length) return '';
  var N = CFG.ns, t = caTotals(), one = a.ids.length === 1 ? a.saved[0].t : null;
  var ppl0 = function (n) { return nf(n) + ' ' + plural(n, 'человек', 'человека', 'человек'); };
  var title = one ? 'ЦА отчёта · v' + one.v + ' — подтверждена владельцем' : 'ЦА владельцев у ' + a.saved.length + ' из ' + a.ids.length + ' отчётов';
  var text = one ? 'Сотрудники, где ' + esc(one.conds || '—') + '. Утвердил ' + esc(one.by || '—') + (one.at ? ', ' + esc(one.at) : '') + '.'
    : 'У отчётов с ЦА владельца её состав, у остальных — права доступа. Вместе — <b>' + ppl0(t.ca) + '</b>.';
  return '<div class="' + N + '-scopebar">' +
    '<div class="' + N + '-sb-col"><div class="' + N + '-cap2">Целевая аудитория</div>' +
      '<div class="' + N + '-as-t">' + esc(title) + '<span class="' + N + '-sig-chip good">' + ppl0(t.ca) + '</span></div></div>' +
    '<div class="' + N + '-sb-col ' + N + '-sb-set"><div class="' + N + '-as-x">' + text + ' <span class="' + N + '-as-h">Отчёт показывает всех зрителей, ЦА подсвечена. Только ЦА — кнопка «Показать только ЦА отчёта» выше.</span></div></div></div>';
}

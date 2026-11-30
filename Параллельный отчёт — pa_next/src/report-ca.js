// Сохранённая ЦА отчёта (custom CA). Встраивается в рендерер шапки сборкой tools/parallel/ui_report_ca.py.
// Данные: секция ta SQL шапки (строка на отчёт: k — id, n — версия, parent — JSON условий), логин и владельцы — из
// модели каталога (window.__paNext.taCat: me, meta), выбор каталога — window.__paNext.intent.cat.
// Запись — n8n-флоу pa_next_ta_save: POST text/plain (без preflight из песочницы), владельца и версию проверяет флоу.
var TA_URL = '__TA_URL__';
var TA_DIMS = ['org', 'spec', 'stream', 'hq', 'it', 'head', 'adg'];
var TA_MAX_VALUES = 500;
function taState() {
  if (!state.ta) state.ta = { manual: false, auto: null, off: {}, local: {}, dlg: null };
  return state.ta;
}
function taStr(a) {
  var out = [], seen = {};
  (Array.isArray(a) ? a : []).forEach(function (v) { var s = String(v == null ? '' : v); if (s !== '' && !seen[':' + s]) { seen[':' + s] = true; out.push(s); } });
  return out.sort();
}
// Условия ЦА отчёта → объект строки шапки (ключ head → heads; списков людей у ЦА отчёта нет).
function taConds(j) {
  var h = taStr(j.head)[0] || '';
  return { org: taStr(j.org), spec: taStr(j.spec), stream: taStr(j.stream), hq: taStr(j.hq), it: taStr(j.it),
    heads: h === '1' || h === 'n' ? h : '', adg: taStr(j.adg), peopleMode: 'login', people: [] };
}
// Строка шапки → filters запроса (ключ head, значения строками без повторов, по алфавиту).
function taFilters(c) {
  return { org: taStr(c.org), spec: taStr(c.spec), stream: taStr(c.stream), hq: taStr(c.hq), it: taStr(c.it), head: c.heads ? [c.heads] : [], adg: taStr(c.adg) };
}
// Совпадают ли условия строки с ЦА отчёта (без порядка значений). Список людей — всегда «не совпадает».
function taSame(c, t) {
  if (!c || !t || (c.people && c.people.length)) return false;
  return JSON.stringify(taFilters(c)) === JSON.stringify(taFilters(t));
}
// Значения, которых больше нет в текущей структуре (справочники шапки), — ЦА устарела.
function taStale(c) {
  var out = [], adg = {};
  MODEL.adg.forEach(function (g) { adg[':' + g.name] = true; });
  c.org.forEach(function (v) { if (!MODEL.staffBy.org[v]) out.push(v); });
  ['spec', 'stream', 'hq', 'it'].forEach(function (k) { c[k].forEach(function (v) { if (!Object.prototype.hasOwnProperty.call(MODEL.staffBy[k], v)) out.push(v); }); });
  c.adg.forEach(function (v) { if (!adg[':' + v]) out.push(v); });
  return out;
}
function taServer() {
  if (state.taSrc === rawData && state.taRows) return state.taRows;
  var F = CFG.fields, rows = {};
  rawData.forEach(function (r) {
    if (!r || String(r[F.section] || '') !== 'ta') return;
    var j = null;
    try { j = JSON.parse(String(r[F.parent] || '')); } catch (ignore) { j = null; }
    var id = String(r[F.k] || ''), v = Math.round(num(r[F.n]) || 0);
    if (!j || !/^\d+$/.test(id) || v < 1) return;
    var c = taConds(j);
    rows[id] = { id: id, v: v, c: c, by: String(j.by || ''), at: String(j.at || ''), size: num(j.size), comment: String(j.comment || ''), stale: taStale(c) };
  });
  state.taSrc = rawData; state.taRows = rows;
  return rows;
}
// Действующая ЦА отчёта: сохранённая в этой сессии (ответ флоу) важнее выгрузки, если её версия не старше.
function taOf(id) {
  if (id == null) return null;
  var s = taServer()[String(id)] || null, l = taState().local[String(id)] || null;
  if (l && (!s || l.v >= s.v)) return l.gone ? null : l;
  return s;
}
// Версия, которую видит человек: 0 — ЦА нет. После снятия в этой сессии — версия снятия (её знает флоу).
function taVersion(id) {
  var s = taServer()[String(id)] || null, l = taState().local[String(id)] || null;
  return Math.max(s ? s.v : 0, l ? l.v : 0);
}
function taCtx() {
  var S = window.__paNext || {}, cat = S.taCat || null, t = S.intent && S.intent.cat, m = {};
  ((t && t.mask) || []).forEach(function (f) { m[f.column] = (f.value || []).map(String); });
  var mode = (m.mode_param || [])[0] || 'report', ids = mode === 'report' ? (m.sel_f || []) : [];
  var one = ids.length === 1 ? ids[0] : null, meta = one && cat && cat.meta ? cat.meta[one] || null : null;
  var me = cat && cat.me ? String(cat.me).trim().toLowerCase() : '';
  var owners = meta ? (meta.owners || []).map(function (o) { return String(o).trim().toLowerCase(); }).filter(Boolean) : [];
  return { ids: ids, one: one, name: meta ? String(meta.dash_nm || '') : '', me: me, owners: owners, owner: !!me && owners.indexOf(me) >= 0 };
}
function taAt(s) {
  var m = /^(\d{4})-(\d{2})-(\d{2})[ T](\d{2}):(\d{2})/.exec(String(s || ''));
  return m ? m[3] + '.' + m[2] + '.' + m[1] + ' ' + m[4] + ':' + m[5] : String(s || '');
}
function taTip(t) {
  var rows = [{ label: 'Сохранил', value: t.by || '—' }, { label: 'Когда', value: taAt(t.at) || '—' }];
  if (t.size) rows.push({ label: 'Размер при сохранении', value: ppl(t.size) });
  var note = t.local ? 'Сохранено сейчас — у остальных появится в течение 30 минут.' : '';
  if (t.stale && t.stale.length) note = 'Этих значений больше нет в структуре: ' + t.stale.slice(0, 5).join(', ') + (t.stale.length > 5 ? ' и ещё ' + (t.stale.length - 5) : '') + '. Владельцу стоит пересохранить ЦА.';
  return { title: 'ЦА отчёта · v' + t.v, text: t.comment ? '«' + t.comment + '»' : 'Отчёт открывается по этим условиям у всех.', rows: rows, note: note };
}
// Для каталога: пометка «ЦА» у отчёта (window.__paNext.taInfo).
function taInfo(id) {
  var t = taOf(id);
  return t ? { v: t.v, by: t.by, at: taAt(t.at), comment: t.comment, stale: (t.stale || []).slice(), local: !!t.local } : null;
}
// Бейдж в заголовке строки: применены ровно условия ЦА выбранного отчёта.
function taStatus(pend, a) {
  var c = taCtx(), t = c.one ? taOf(c.one) : null;
  if (pend || !t || !taSame(a, t.c)) return '';
  return '<em class="ta' + (t.stale && t.stale.length ? ' warn' : '') + '"' + tip(taTip(t)) + '>ЦА отчёта · v' + t.v + (t.stale && t.stale.length ? ' · устарела' : '') + '</em>';
}
// Строка действий ЦА отчёта (после заголовка): несовпадение и «Вернуть», подсказка для нескольких отчётов, кнопки владельца.
function taBarHtml(d, a, pend) {
  var c = taCtx(), N = CFG.ns, S = taState(), h = '';
  if (c.ids.length > 1) {
    var k = c.ids.filter(function (id) { return !!taOf(id); }).length;
    if (k) h += '<span class="' + N + '-ta-hint">У ' + k + ' из ' + c.ids.length + ' отчётов есть своя ЦА — выбери один, чтобы смотреть по ней</span>';
    return h ? '<div class="' + N + '-ta">' + h + '</div>' : '';
  }
  if (!c.one) return '';
  var t = taOf(c.one), same = !!t && !pend && taSame(a, t.c);
  if (t && !same) {
    h += '<span class="' + N + '-ta-diff"' + tip(taTip(t)) + '>' + (S.off[c.one] && !caAttrsOn(a) ? 'ЦА отчёта снята на время' : 'Не совпадает с ЦА отчёта') + '</span>' +
      '<button type="button" class="' + N + '-btn sm" data-ta-restore="1">Вернуть ЦА отчёта</button>';
  }
  if (same && t.local) h += '<span class="' + N + '-ta-note">сохранено · у остальных — в течение 30 минут</span>';
  if (c.owner) {
    var why = '';
    if (pend) why = 'Сначала примени условия кнопкой «Применить».';
    else if (caPeopleOn(a)) why = 'Списки людей в ЦА отчёта не сохраняются — убери список или сохрани без него.';
    else if (!caAttrsOn(a)) why = 'Задай условия строки «Целевая аудитория» и нажми «Применить».';
    else if (same) why = 'Эти условия уже сохранены как ЦА отчёта.';
    else if (TA_DIMS.some(function (k2) { return taFilters(a)[k2].length > TA_MAX_VALUES; })) why = 'В одном условии больше ' + TA_MAX_VALUES + ' значений — сократи выбор.';
    h += '<button type="button" class="' + N + '-btn sm' + (why ? '' : ' primary') + '" data-ta-save="1"' + (why ? ' aria-disabled="true"' : '') +
      tip({ title: 'Сохранить как ЦА отчёта', text: why || 'Применённые условия станут ЦА отчёта «' + c.name + '»: по ним его будут открывать все.', note: 'Сохранить может только владелец отчёта.' }) + '>Сохранить как ЦА отчёта</button>';
    if (t) h += '<button type="button" class="' + N + '-btn sm" data-ta-drop="1"' + tip({ title: 'Снять ЦА отчёта', text: 'Отчёт снова будет открываться по правам доступа.' }) + '>Снять ЦА</button>';
  }
  return h ? '<div class="' + N + '-ta">' + h + '</div>' : '';
}
// Подстановка ЦА отчёта при выборе одного отчёта. Ручной выбор человека в этой сессии важнее; незаконченная
// правка (черновик ≠ применённому, открытая выпадашка или окно) не перетирается.
function taSync() {
  var api = state.taApi, S = taState();
  if (!api) return;
  var c = taCtx(), t = c.one && !S.off[c.one] ? taOf(c.one) : null;
  var busy = !caSame(state.draft, state.applied) || !!state.dd || !!state.peopleClose || !!S.dlg;
  if (busy || S.manual) { api.render(); return; }
  if (t) {
    S.auto = c.one;
    if (taSame(state.applied, t.c)) { api.render(); return; }
    state.draft = caCopy(t.c); state.applied = caCopy(t.c);
    api.render(); api.emit(); return;
  }
  if (S.auto != null) {
    S.auto = null;
    if (caAttrsOn(state.applied)) { state.draft = caEmpty(); state.applied = caEmpty(); api.render(); api.emit(); return; }
  }
  api.render();
}
// Ручные «Применить» / «Сбросить» строки (до изменения state.applied).
function taManual(kind, d) {
  var S = taState();
  if (kind === 'reset') { if (S.auto != null) S.off[S.auto] = true; S.auto = null; S.manual = false; return; }
  var t = S.auto != null ? taOf(S.auto) : null;
  if (t && taSame(d, t.c)) return;
  S.manual = caAttrsOn(d); S.auto = null;
}
function taShow(id) {
  var S = taState(), t = taOf(id), api = state.taApi;
  if (!t || !api) return;
  S.off[id] = false; S.manual = false; S.auto = id;
  state.draft = caCopy(t.c); state.applied = caCopy(t.c);
  if (state.dd) api.openDd(null); else api.render();
  api.emit();
}
function taUuid() {
  try { if (window.crypto && typeof window.crypto.randomUUID === 'function') return window.crypto.randomUUID(); } catch (ignore) { /* незащищённый контекст */ }
  var b = [], i;
  for (i = 0; i < 16; i++) b.push(Math.floor(Math.random() * 256));
  try { if (window.crypto && window.crypto.getRandomValues) b = Array.prototype.slice.call(window.crypto.getRandomValues(new Uint8Array(16))); } catch (ignore) { /* без crypto */ }
  b[6] = (b[6] & 15) | 64; b[8] = (b[8] & 63) | 128;
  var x = b.map(function (v) { return (v < 16 ? '0' : '') + v.toString(16); }).join('');
  return x.slice(0, 8) + '-' + x.slice(8, 12) + '-' + x.slice(12, 16) + '-' + x.slice(16, 20) + '-' + x.slice(20);
}
// Один запрос во флоу. null — сети нет (это не ответ флоу).
function taSend(payload) {
  // Сеть из песочницы Proteus к n8n есть (проба файла 8 с боевого борда 60260, 20.11.2026) — вопреки общему гайду (SB-01).
  // eslint-disable-next-line no-restricted-globals
  if (typeof fetch !== 'function') return Promise.resolve(null);
  // eslint-disable-next-line no-restricted-globals
  return fetch(TA_URL, { method: 'POST', mode: 'cors', credentials: 'omit', cache: 'no-store', headers: { 'Content-Type': 'text/plain' }, body: JSON.stringify(payload) })
    .then(function (r) {
      return r.text().then(function (tx) {
        var json = null;
        try { json = JSON.parse(tx); } catch (ignore) { json = null; }
        return { ok: r.ok, status: r.status, json: json };
      });
    }).catch(function () { return null; });
}
// Проверки до отправки (флоу проверит то же самое; здесь — чтобы не слать заведомо отклоняемое).
function taValidate(p) {
  if (!/^[A-Za-z0-9._@-]{1,128}$/.test(p.login || '')) return 'Логин не получен от каталога — обнови отчёт и попробуй ещё раз.';
  if (!/^\d{1,18}$/.test(String(p.dashboard_id))) return 'Выбери в каталоге один отчёт.';
  if (p.action !== 'save') return '';
  var any = false, k;
  for (k in p.filters) if (Object.prototype.hasOwnProperty.call(p.filters, k)) {
    if (p.filters[k].length > TA_MAX_VALUES) return 'В одном условии больше ' + TA_MAX_VALUES + ' значений — сократи выбор.';
    if (p.filters[k].length) any = true;
  }
  if (!any) return 'Задай хотя бы одно условие.';
  if (p.comment && p.comment.length > 500) return 'Комментарий длиннее 500 символов.';
  return '';
}
// Текст по ответу флоу (задание фронтендеру, §6).
function taError(res) {
  if (!res || res.status >= 500) return 'Не удалось сохранить. Проверь соединение и попробуй ещё раз — условия не пропали.';
  var j = res.json || {}, e = String(j.error || ''), dt = j.detail || {};
  if (res.status === 403) return 'Сохранить или снять ЦА отчёта может его владелец: ' + ((dt.owners || []).join(', ') || '—') + '.';
  if (res.status === 404) return 'У отчёта нет владельцев в источнике — сохранить ЦА нельзя.';
  if (res.status === 401) return 'Логин не получен от каталога — обнови отчёт и попробуй ещё раз.';
  if (res.status === 409 && e === 'nothing_to_deactivate') return 'ЦА отчёта уже сняли.';
  if (res.status === 409 && e === 'version_conflict') {
    return 'Пока ты редактировал, ' + (dt.saved_by || 'кто-то') + ' сохранил v' + (dt.current_version != null ? dt.current_version : '?') + '. Твои условия не сохранены.';
  }
  if (res.status === 400) return 'Условия не прошли проверку (' + (e || 'bad_request') + (dt && typeof dt === 'string' ? ': ' + dt : '') + '). Смени условия и попробуй ещё раз.';
  return 'Не удалось сохранить (ответ ' + res.status + '). Попробуй ещё раз — условия не пропали.';
}
function taListHtml(c) {
  var N = CFG.ns, h = '';
  CFG.kinds.forEach(function (o) {
    var pk = picked(c, o.k);
    if (pk.length) h += '<li><span>' + esc(o.l) + '</span><b>' + esc(pk.join(', ')) + '</b></li>';
  });
  return '<ul class="' + N + '-ta-list">' + h + '</ul>';
}
// Окно сохранения / снятия. request_id — один на окно: повторная отправка в этом окне идёт с ним же.
function taOpen(action) {
  var S = taState(), api = state.taApi, c = taCtx();
  if (!api || !c.one || S.dlg) return;
  if (state.dd) api.openDd(null);
  var id = c.one, a = caCopy(state.applied), t = taOf(id), N = CFG.ns, C = CFG.colors, F = CFG.fonts.family;
  var size = !caPeopleOn(a) && !(a.adg.length && !MODEL.adgExact) ? caFacet(a).n : null;
  var dlg = { action: action, id: id, request: taUuid(), expected: taVersion(id), sending: false };
  var layer = document.createElement('div'), block = api.overlay.closest('.pa-next-shell') || api.overlay;
  var oldInert = block.inert, oldHidden = block.getAttribute('aria-hidden');
  layer.className = 'pa-next-people pa-next-ta-dlg';
  var save = action === 'save';
  layer.innerHTML = '<style>' + [
    '.pa-next-people{position:fixed;inset:0;z-index:100200;background:rgba(35,39,46,.16);font:400 12.5px/1.4 ' + F + ';color:' + C.ink2 + '}',
    '.pa-next-people *{box-sizing:border-box}',
    '.pa-next-people-dialog{position:absolute;left:50%;top:24px;transform:translateX(-50%);width:min(480px,calc(100% - 24px));display:flex;flex-direction:column;background:' + C.card + ';border:1px solid ' + C.line + ';border-radius:10px;box-shadow:0 10px 28px rgba(20,30,50,.18);overflow:hidden}',
    '.pa-next-people-head{padding:14px 16px 10px;flex-shrink:0}',
    '.pa-next-people h2{font:700 14.5px/1.4 ' + F + ';color:' + C.ink + ';margin:0 0 2px}',
    '.pa-next-people p{margin:6px 0 0;font-size:11.5px;line-height:1.4}',
    '.pa-next-people-body{padding:0 16px 12px;overflow:auto;overscroll-behavior:contain;min-height:0}',
    '.pa-next-people label{display:block;font-size:10.5px;text-transform:uppercase;letter-spacing:.5px;margin:12px 0 6px}',
    '.pa-next-people textarea{display:block;width:100%;height:64px;resize:vertical;border:1px solid ' + C.line + ';border-radius:9px;padding:8px 10px;font:400 12.5px/1.4 ' + F + ';color:' + C.ink + ';background:' + C.card + '}',
    '.pa-next-people-errors{color:#a12c2c;overflow-wrap:anywhere;white-space:pre-line;font-size:11.5px;margin-top:8px}',
    '.pa-next-people-status{font-size:11.5px;margin-top:8px;min-height:16px}',
    '.pa-next-people-foot{display:flex;align-items:center;justify-content:flex-end;flex-wrap:wrap;gap:8px;padding:10px 16px;border-top:1px solid ' + C.line + ';flex-shrink:0}',
    '.pa-next-people :is(button,textarea):focus-visible{outline:2px solid ' + C.act + ';outline-offset:2px}',
    '.pa-next-people button[disabled]{opacity:.45;cursor:default}',
    '.' + N + '-ta-list{list-style:none;margin:8px 0 0;padding:0;display:flex;flex-direction:column;gap:4px}',
    '.' + N + '-ta-list li{display:flex;gap:8px}.' + N + '-ta-list li span{flex:0 0 150px;color:' + C.mut + '}.' + N + '-ta-list li b{font-weight:700;color:' + C.ink + ';overflow-wrap:anywhere}'
  ].join('') + '</style>' +
    '<div class="pa-next-people-dialog" role="dialog" aria-modal="true" aria-labelledby="pa-next-ta-title">' +
      '<div class="pa-next-people-head"><h2 id="pa-next-ta-title">' + (save ? 'Сохранить ЦА отчёта' : 'Снять ЦА отчёта') + '</h2><p>' + esc(c.name || ('Отчёт ' + id)) + '</p></div>' +
      '<div class="pa-next-people-body">' +
        (save
          ? taListHtml(a) +
            '<p>' + (size != null ? 'В ЦА сейчас <b>' + ppl(size) + '</b>.' : 'Размер ЦА посчитается после сохранения.') + ' ЦА пересчитывается по свежему штату каждый день.</p>' +
            '<p>' + (t ? 'Сейчас у отчёта v' + t.v + ' — ' + esc(t.by || '—') + ', ' + esc(taAt(t.at)) + '. Новая версия заменит её.' : 'У отчёта ещё нет сохранённой ЦА.') + '</p>' +
            '<label for="pa-next-ta-comment">Для кого отчёт (необязательно)</label><textarea id="pa-next-ta-comment" maxlength="500" placeholder="Например: аналитики розницы"></textarea>'
          : '<p>' + (t ? 'Сейчас у отчёта v' + t.v + ' — ' + esc(t.by || '—') + ', ' + esc(taAt(t.at)) + '.' : '') + ' После снятия отчёт будет открываться по правам доступа.</p>') +
        '<p>У остальных изменение появится в течение 30 минут.</p>' +
        '<div class="pa-next-people-status" role="status" aria-live="polite"></div><div class="pa-next-people-errors" role="alert"></div>' +
      '</div><div class="pa-next-people-foot">' +
        '<button type="button" class="' + N + '-btn" data-ta-act="show" hidden>Показать сохранённую</button>' +
        '<button type="button" class="' + N + '-btn" data-ta-act="over" hidden></button>' +
        '<button type="button" class="' + N + '-btn" data-ta-act="cancel">Отмена</button>' +
        '<button type="button" class="' + N + '-btn primary" data-ta-act="send">' + (save ? 'Сохранить' : 'Снять ЦА') + '</button></div></div>';
  document.body.appendChild(layer);
  var area = layer.querySelector('textarea'), statusNode = layer.querySelector('[role=status]'), errNode = layer.querySelector('[role=alert]');
  var sendBtn = layer.querySelector('[data-ta-act=send]'), overBtn = layer.querySelector('[data-ta-act=over]'), showBtn = layer.querySelector('[data-ta-act=show]');
  if (area && t) area.value = t.comment || '';
  block.inert = true; block.setAttribute('aria-hidden', 'true');
  // iframe отчёта бывает выше окна браузера: окно — в видимой полосе (её считает main.js).
  var band = (window.__paNext && window.__paNext.visibleBand) || { top: 0, bottom: window.innerHeight };
  var dialogNode = layer.querySelector('[role=dialog]'), top = Math.max(0, band.top), bottom = Math.min(window.innerHeight, band.bottom);
  dialogNode.style.maxHeight = Math.max(160, bottom - top - 24) + 'px';
  dialogNode.style.top = Math.max(top + 12, top + (bottom - top - dialogNode.offsetHeight) / 2) + 'px';
  function close() {
    if (layer.parentNode) layer.parentNode.removeChild(layer);
    block.inert = oldInert;
    if (oldHidden === null) block.removeAttribute('aria-hidden'); else block.setAttribute('aria-hidden', oldHidden);
    S.dlg = null;
  }
  dlg.close = close; S.dlg = dlg;
  function payload() {
    var p = { action: action, login: c.me, request_id: dlg.request, dashboard_id: Number(id), expected_version: dlg.expected };
    if (save) {
      p.filters = taFilters(a);
      if (size != null) p.ca_size = Math.max(0, Math.round(size));
      var cm = area ? area.value.trim() : '';
      if (cm) p.comment = cm;
    }
    return p;
  }
  function done(res) {
    var j = res.json || {}, v = Math.round(Number(j.version)) || dlg.expected + 1;
    if (save) {
      S.local[id] = { id: id, v: v, c: caCopy(a), by: String(j.saved_by || c.me), at: String(j.saved_at || ''), size: j.ca_size != null ? Number(j.ca_size) : size,
        comment: area ? area.value.trim() : '', stale: [], local: true };
      S.off[id] = false; S.manual = false; S.auto = id;
    } else {
      S.local[id] = { id: id, v: v, gone: true }; S.auto = null; S.manual = caAttrsOn(state.applied);
    }
    close(); api.render();
    if (window.__paNext && window.__paNext.taRerenderCat) window.__paNext.taRerenderCat();
  }
  function go() {
    if (dlg.sending) return;
    var p = payload(), bad = taValidate(p);
    errNode.textContent = bad;
    if (bad) return;
    dlg.sending = true; sendBtn.disabled = true; overBtn.hidden = true; showBtn.hidden = true;
    statusNode.textContent = save ? 'Сохраняем…' : 'Снимаем…';
    taSend(p).then(function (res) {
      dlg.sending = false; sendBtn.disabled = false; statusNode.textContent = '';
      if (!layer.parentNode) return;
      if (res && res.status === 200 && res.json && res.json.ok) { done(res); return; }
      errNode.textContent = taError(res);
      var j = (res && res.json) || {}, dt = j.detail || {};
      if (res && res.status === 409 && j.error === 'version_conflict' && dt.current_version != null) {
        var cur = Math.round(Number(dt.current_version));
        // Версии нет на экране (ещё не выгружена или ЦА сняли): владелец решает сам — с тем же request_id.
        overBtn.textContent = (save ? 'Сохранить поверх v' : 'Снять поверх v') + cur;
        overBtn.hidden = false; overBtn.setAttribute('data-ta-ver', String(cur));
        var seen = taOf(id);
        showBtn.hidden = !(seen && seen.v === cur);
      }
    });
  }
  layer.addEventListener('click', function (ev) {
    var b = ev.target.closest('button'); if (!b || !layer.contains(b)) return;
    var act = b.getAttribute('data-ta-act');
    if (act === 'cancel') { if (!dlg.sending) close(); return; }
    if (act === 'send') { go(); return; }
    if (act === 'over') { dlg.expected = +b.getAttribute('data-ta-ver') || 0; go(); return; }
    if (act === 'show') { close(); taShow(id); }
  });
  layer.addEventListener('keydown', function (ev) {
    if ((ev.key === 'Escape' || ev.keyCode === 27) && !dlg.sending) { ev.preventDefault(); ev.stopPropagation(); close(); }
  });
  (area || sendBtn).focus({ preventScroll: true });
}
// Клики строки ЦА отчёта (делегирование onClick шапки). true — обработано.
function taClick(e, trigger) {
  if (trigger(e.target, 'data-ta-restore')) { var c = taCtx(); if (c.one) taShow(c.one); return true; }
  var sb = trigger(e.target, 'data-ta-save');
  if (sb) { if (sb.getAttribute('aria-disabled') !== 'true') taOpen('save'); return true; }
  if (trigger(e.target, 'data-ta-drop')) { taOpen('deactivate'); return true; }
  return false;
}
function taBind() {
  var S = window.__paNext;
  if (!S) return;
  S.taInfo = taInfo;
  S.taNotify = taSync;
}

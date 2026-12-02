// Сохранённая ЦА отчёта (custom CA). Встраивается в рендерер шапки сборкой tools/parallel/ui_report_ca.py.
// Данные: секция ta SQL шапки (строка на отчёт: k — id, n — версия, parent — JSON условий), логин и владельцы — из
// модели каталога (window.__paNext.taCat: me, meta), выбор каталога — window.__paNext.intent.cat.
// Правило (владелец 02.12): ЦА отчёта — ОПРЕДЕЛЕНИЕ ЦА, не фильтр. Отчёт открывается со всеми зрителями; у отчёта с
// сохранённой ЦА «Охват ЦА», колонка «ЦА» каталога, «Кто смотрит» и «Динамика» по ЦА считаются по её составу (SQL:
// prod_proteus.pa_next_ta_member, report_ta_sql.ta_overlay), у остальных — по правам. В фильтры ca_*_f уходят только свои
// условия строки; «Показать только ЦА отчёта» во вкладке ставит условия ЦА в строку явно (пилюлями).
// Настройка и сохранение — вкладка панели «Настрой свою ЦА» (taPanelHtml, над воронкой «Путь ЦА»). Запись — n8n-флоу
// pa_next_ta_save: POST text/plain (без preflight из песочницы), владельца и версию проверяет флоу.
var TA_URL = '__TA_URL__';
var TA_DIMS = ['org', 'spec', 'stream', 'hq', 'it', 'head', 'adg'];
var TA_MAX_VALUES = 500;
function taState() {
  if (!state.ta) state.ta = { local: {}, comment: {}, ui: {}, attempt: null, sent: null, arm: null };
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
  return { ids: ids, one: one, name: meta ? String(meta.dash_nm || '') : '', me: me, owners: owners, owner: !!me && owners.indexOf(me) >= 0, mode: mode };
}
// ЦА, по которой сейчас считается борд: свои условия строки, иначе ЦА выбранного отчёта, иначе — по правам.
function taActive() {
  if (caAttrsOn(state.applied)) return null;
  var c = taCtx();
  return c.one ? taOf(c.one) : null;
}
function taEffMask() { return maskOf(state.applied); }   // ЦА отчёта не фильтрует (02.12)
function taAt(s) {
  var m = /^(\d{4})-(\d{2})-(\d{2})[ T](\d{2}):(\d{2})/.exec(String(s || ''));
  return m ? m[3] + '.' + m[2] + '.' + m[1] + ' ' + m[4] + ':' + m[5] : String(s || '');
}
function taSize(c) { return !caPeopleOn(c) && !(c.adg.length && !MODEL.adgExact) ? caFacet(c).n : null; }
function taTip(t) {
  var rows = [{ label: 'Сохранил', value: t.by || '—' }, { label: 'Когда', value: taAt(t.at) || '—' }];
  if (t.size) rows.push({ label: 'Размер при сохранении', value: ppl(t.size) });
  var note = t.local ? 'Сохранено сейчас — у остальных появится в течение 30 минут.' : 'Свои условия в строке её перекрывают. Настроить — вкладка «Настрой свою ЦА» справа.';
  if (t.stale && t.stale.length) note = 'Этих значений больше нет в структуре: ' + t.stale.slice(0, 5).join(', ') + (t.stale.length > 5 ? ' и ещё ' + (t.stale.length - 5) : '') + '. Владельцу стоит пересохранить ЦА.';
  return { title: 'ЦА отчёта · v' + t.v, text: t.comment ? '«' + t.comment + '»' : 'Отчёт открывается по этим условиям у всех.', rows: rows, note: note };
}
// Для каталога: пометка «ЦА» у отчёта (window.__paNext.taInfo).
function taInfo(id) {
  var t = taOf(id);
  if (!t) return null;
  var conds = [];
  CFG.kinds.forEach(function (o) { var pk = picked(t.c, o.k); if (pk.length) conds.push(o.l + ': ' + pk.join(', ')); });
  return { v: t.v, by: t.by, at: taAt(t.at), comment: t.comment, stale: (t.stale || []).slice(), local: !!t.local, size: t.size, conds: conds.join(' · '),
    server: !!taServer()[String(id)] };
}
// Заголовок строки: действует ЦА отчёта (или свои условия ровно её) — бейдж вместо «по правам доступа».
function taStatus(pend, a) {
  var c = taCtx(), t = c.one ? taOf(c.one) : null;
  if (pend || !t || (caAttrsOn(a) && !taSame(a, t.c))) return '';
  var st = t.stale && t.stale.length;
  var tt = taTip(t);
  tt.note = (caAttrsOn(a) ? 'Строка сужает зрителей до условий ЦА отчёта. Всех зрителей — «Сбросить».' : 'Отчёт показывает всех зрителей, ЦА отчёта только подсвечена: «Охват ЦА», «Кто смотрит» и «Динамика» по ЦА. Только ЦА — кнопка во вкладке «Настрой свою ЦА».') + (tt.note ? ' ' + tt.note : '');
  return '<em class="ta' + (st ? ' warn' : '') + '"' + tip(tt) + '>' + (caAttrsOn(a) ? 'только ЦА отчёта' : 'ЦА отчёта · v' + t.v) + (st ? ' · устарела' : '') + '</em>';
}
// «сотрудников N» строки без условий: при ЦА отчёта — её размер.
function taCntHtml() {
  var t = taActive();
  if (!t) return '';
  var n = taSize(t.c);
  return n == null ? 'ЦА отчёта' : 'в ЦА отчёта <b>' + nf(n) + '</b>';
}
// Выбор каталога / ЦА отчёта поменялись: шлём фильтры, только если действующая ЦА другая.
function taSync() {
  var api = state.taApi, S = taState();
  if (!api) return;
  var key = JSON.stringify(taEffMask());
  if (key !== (S.sent !== null ? S.sent : JSON.stringify(maskOf(state.applied)))) api.emit(); else api.render();
  taRerenderOne();
}
function taRerenderOne() { if (window.__paNext && window.__paNext.taRerenderOne) window.__paNext.taRerenderOne(); }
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
// Запасной путь (02.12): у чарта на бою закрыта сеть (CSP) — тот же запрос ссылкой GET в новой вкладке через openLink
// Proteus. Тело — JSON в параметре p (base64url, UTF-8); флоу отвечает страницей с результатом (задание — файл 15 папки ЦА).
var TA_LINK_MAX = 7500;
function taLinkUrl(p) {
  var b = btoa(unescape(encodeURIComponent(JSON.stringify(p)))).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
  return TA_URL + '?p=' + b;
}
function taCopy(text, done) {
  function legacy() {
    var ta = document.createElement('textarea'); ta.value = text; ta.style.cssText = 'position:fixed;left:-9999px;top:0';
    document.body.appendChild(ta); ta.select(); var ok = false;
    try { ok = document.execCommand('copy'); } catch (ignore) { ok = false; }
    document.body.removeChild(ta); done(ok);
  }
  try { if (navigator.clipboard && navigator.clipboard.writeText) { navigator.clipboard.writeText(text).then(function () { done(true); }, legacy); return; } } catch (ignore) { /* нет Clipboard API */ }
  legacy();
}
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
    return 'Пока ты настраивал, ' + (dt.saved_by || 'кто-то') + ' сохранил v' + (dt.current_version != null ? dt.current_version : '?') + '. Твои условия не сохранены.';
  }
  if (res.status === 400) return 'Условия не прошли проверку (' + (e || 'bad_request') + (dt && typeof dt === 'string' ? ': ' + dt : '') + '). Смени условия и попробуй ещё раз.';
  return 'Не удалось сохранить (ответ ' + res.status + '). Попробуй ещё раз — условия не пропали.';
}
// ---------- Вкладка «Настрой свою ЦА» (разметка — в панели, классы pa-next-ta-*) ----------
function taChips(c, mark) {
  var h = '';
  CFG.kinds.forEach(function (o) {
    var pk = picked(c, o.k);
    if (pk.length) h += '<span class="pa-next-ta-chip' + (mark ? ' ' + mark : '') + '"><i>' + esc(o.l) + '</i>' + esc(pk.join(', ')) + '</span>';
  });
  return h;
}
// Что поменяется: значения новой ЦА, которых не было, и убранные (по разрезам, подписи — как в строке).
function taDiff(c, t) {
  var a = taFilters(c), b = taFilters(t), add = caEmpty(), del = caEmpty(), any = false;
  TA_DIMS.forEach(function (k) {
    var dk = k === 'head' ? 'heads' : k;
    a[k].forEach(function (v) { if (b[k].indexOf(v) < 0) { any = true; if (dk === 'heads') add.heads = v; else add[dk].push(v); } });
    b[k].forEach(function (v) { if (a[k].indexOf(v) < 0) { any = true; if (dk === 'heads') del.heads = v; else del[dk].push(v); } });
  });
  return any ? taChips(add, 'add') + taChips(del, 'del') : '';
}
function taSteps(c) {
  var who = !c.me ? '<div class="pa-next-ta-note warn">Логин не получен от каталога — обнови отчёт.</div>'
    : c.owner ? '<div class="pa-next-ta-note ok">✓ Ты владелец этого отчёта — сохранение пройдёт.</div>'
      : '<div class="pa-next-ta-note warn">Ты не владелец — сохранение не пройдёт. Владельцы: <b>' + esc(c.owners.join(', ') || '—') + '</b>.</div>';
  return '<div class="pa-next-ta-card"><div class="pa-next-ta-k">Как это работает</div><ol class="pa-next-ta-steps">' +
    '<li>Выбери в каталоге <b>один отчёт</b>.</li>' +
    '<li>В строке <b>«Целевая аудитория»</b> сверху задай условия и нажми <b>«Применить»</b>. Воронка ниже покажет эту ЦА.</li>' +
    '<li>Нажми <b>«Сохранить ЦА отчёта»</b>. Записываем только от владельцев отчёта.</li>' +
    '<li>Через <b>30 минут</b> отчёт у всех откроется по этой ЦА. Поменять — настрой заново и сохрани ещё раз: действует последняя.</li>' +
    '</ol>' + (c.one ? who : '') + '</div>';
}
function taPanelHtml() {
  var c = taCtx(), S = taState(), a = state.applied, d = state.draft, pend = !caSame(d, a);
  if (!c.one) {
    var k = c.ids.filter(function (id) { return !!taOf(id); }).length;
    return '<div class="pa-next-ta">' + '<div class="pa-next-ta-main"><div class="pa-next-ta-card pa-next-ta-empty"><b>' +
      (c.ids.length > 1 ? 'Выбери в каталоге один отчёт' : 'Выбери в каталоге отчёт') + '</b>' +
      (c.ids.length > 1 ? 'Сейчас выбрано ' + c.ids.length + (k ? ', своя ЦА есть у ' + k : '') + '. ЦА настраивается для каждого отчёта отдельно: одну ЦА для нескольких отчётов сохрани по очереди.'
        : 'Здесь можно сохранить целевую аудиторию отчёта — по ней его будут открывать все.') +
      '</div></div>' + taSteps(c) + '</div>';
  }
  var t = taOf(c.one), user = caAttrsOn(a), ui = S.ui[c.one] || {};
  var now = '<div class="pa-next-ta-card"><div class="pa-next-ta-k">Сейчас у отчёта «' + esc(c.name || c.one) + '»</div>';
  if (t) {
    now += '<div class="pa-next-ta-meta"><b>v' + t.v + '</b><span>сохранил <b>' + esc(t.by || '—') + '</b></span><span>' + esc(taAt(t.at)) + '</span>' +
      (t.size ? '<span>' + ppl(t.size) + '</span>' : '') + '</div><div class="pa-next-ta-chips">' + taChips(t.c) + '</div>' +
      (t.comment ? '<div class="pa-next-ta-sub">«' + esc(t.comment) + '»</div>' : '') +
      (t.stale && t.stale.length ? '<div class="pa-next-ta-note warn">Этих значений больше нет в структуре: <b>' + esc(t.stale.join(', ')) + '</b>. Пересохрани ЦА.</div>' : '') +
      (t.local ? '<div class="pa-next-ta-note ok">✓ <b>Сохранено как v' + t.v + '.</b> У всех появится в течение 30 минут — до этого отчёт открывается по прежней ЦА.</div>' : '');
  } else now += '<div>Своей ЦА нет — отчёт открывается <b>по правам доступа</b>.</div>';
  // какая ЦА сейчас в цифрах панели
  now += '<div class="pa-next-ta-sub">' + (user
    ? (t && taSame(a, t.c) ? 'Сейчас показаны только люди ЦА отчёта (условия в строке «Целевая аудитория»).'
      : 'Сейчас зрители сужены твоими условиями из строки «Целевая аудитория».')
    : (t ? 'Отчёт показывает всех зрителей, ЦА отчёта подсвечена: «Охват ЦА», «Кто смотрит» и «Динамика» по ЦА.'
      : 'Отчёт показывает всех зрителей, ЦА — по правам доступа.')) + '</div>' +
    (t ? '<div class="pa-next-ta-act">' + (user && taSame(a, t.c)
      ? '<button type="button" class="pa-next-ta-btn" data-ta-panel="all">Показать всех зрителей</button>'
      : (user ? '' : '<button type="button" class="pa-next-ta-btn" data-ta-panel="only">Показать только ЦА отчёта</button>')) + '</div>' : '') + '</div>';
  var form = '<div class="pa-next-ta-card"><div class="pa-next-ta-k">Сохраним — условия из строки «Целевая аудитория»</div>';
  var why = '';
  if (!c.owner) why = c.me ? 'Сохранить может только владелец отчёта.' : 'Логин не получен от каталога — обнови отчёт.';
  else if (pend) why = 'Сначала примени условия в строке кнопкой «Применить».';
  else if (!user) why = 'Задай условия в строке «Целевая аудитория» сверху и нажми «Применить».';
  else if (caPeopleOn(a)) why = 'Списки людей в ЦА отчёта не сохраняются — убери список или сохрани без него.';
  else if (t && taSame(a, t.c)) why = 'Эти условия уже сохранены как ЦА отчёта.';
  else if (TA_DIMS.some(function (k2) { return taFilters(a)[k2].length > TA_MAX_VALUES; })) why = 'В одном условии больше ' + TA_MAX_VALUES + ' значений — сократи выбор.';
  if (user && !pend) {
    var n = taSize(a), diff = t ? taDiff(a, t.c) : '';
    form += '<div class="pa-next-ta-chips">' + taChips(a) + '</div>' +
      '<div class="pa-next-ta-size">' + (n != null ? 'в ЦА <b>' + nf(n) + '</b> ' + plural(n, 'человек', 'человека', 'человек') : 'размер ЦА — после сохранения') + '</div>' +
      (diff ? '<div class="pa-next-ta-k">Что поменяется</div><div class="pa-next-ta-chips">' + diff + '</div>' : '');
  } else form += '<div class="pa-next-ta-sub">' + esc(pend ? 'Условия в строке не применены.' : 'В строке «Целевая аудитория» условий нет.') + '</div>';
  form += '<input type="text" class="pa-next-ta-comment" maxlength="500" placeholder="Для кого отчёт (необязательно)" value="' + esc(S.comment[c.one] != null ? S.comment[c.one] : (t ? t.comment : '')) + '"' + (c.owner ? '' : ' disabled') + '>';
  var busy = !!ui.busy;
  form += '<div class="pa-next-ta-act"><button type="button" class="pa-next-ta-btn primary" data-ta-panel="save"' + (why || busy ? ' disabled' : '') + (why ? ' title="' + esc(why) + '"' : '') + '>' + TA_WRENCH + 'Сохранить ЦА отчёта</button>' +
    (ui.over ? '<button type="button" class="pa-next-ta-btn" data-ta-panel="over"' + (busy ? ' disabled' : '') + '>' + (ui.over.action === 'save' ? 'Сохранить' : 'Снять') + ' поверх v' + ui.over.v + '</button>' : '') +
    (t && c.owner ? '<button type="button" class="pa-next-ta-btn" data-ta-panel="drop"' + (busy ? ' disabled' : '') + '>' + (S.arm === c.one ? 'Точно снять? Нажми ещё раз' : 'Снять ЦА') + '</button>' : '') + '</div>' +
    (why && c.owner ? '<div class="pa-next-ta-sub">' + esc(why) + '</div>' : '') +
    '<div class="pa-next-ta-status" role="status" aria-live="polite">' + esc(ui.status || '') + '</div>' +
    (ui.link ? '<div class="pa-next-ta-note info">' + (ui.link.long ? 'Условий слишком много для ссылки — сократи выбор.'
      : (ui.link.opened ? 'Открыли вкладку n8n — результат ' + (ui.link.action === 'save' ? 'сохранения' : 'снятия') + ' там. ' : 'Отчёт не смог сам открыть n8n. ') +
        'Не открылась — скопируй ссылку и открой её в браузере. У остальных ЦА изменится в течение 30 минут после успеха.') + '</div>' +
      (ui.link.long ? '' : '<div class="pa-next-ta-link"><input type="text" readonly value="' + esc(ui.link.url) + '" aria-label="Ссылка на сохранение ЦА">' +
        '<button type="button" class="pa-next-ta-btn" data-ta-panel="copy">' + esc(ui.copied ? 'Скопировано ✓' : 'Скопировать ссылку') + '</button></div>') : '') +
    (ui.err ? '<div class="pa-next-ta-err" role="alert">' + esc(ui.err) + '</div>' : '') + '</div>';
  return '<div class="pa-next-ta"><div class="pa-next-ta-main">' + now + form + '</div>' + taSteps(c) + '</div>';
}
var TA_WRENCH = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"/></svg>';
// Отправка из вкладки. Попытка с тем же содержимым — тот же request_id (флоу отдаст прежний результат, а не новую версию).
function taSubmit(action, expected) {
  var S = taState(), c = taCtx(), id = c.one;
  if (!id) return;
  var ui = S.ui[id] = S.ui[id] || {};
  if (ui.busy) return;
  var a = caCopy(state.applied), t = taOf(id), save = action === 'save';
  var p = { action: action, login: c.me, request_id: '', dashboard_id: Number(id), expected_version: expected != null ? expected : taVersion(id) };
  if (save) {
    p.filters = taFilters(a);
    var n = taSize(a);
    if (n != null) p.ca_size = Math.max(0, Math.round(n));
    var cm = String(S.comment[id] != null ? S.comment[id] : (t ? t.comment : '')).trim();
    if (cm) p.comment = cm;
  }
  var key = JSON.stringify([action, id, p.filters || null, p.comment || '']);
  if (!S.attempt || S.attempt.key !== key) S.attempt = { key: key, request: taUuid() };
  p.request_id = S.attempt.request;
  var bad = taValidate(p);
  ui.err = bad; ui.over = null; ui.link = null;
  if (bad) { taRerenderOne(); return; }
  ui.busy = true; ui.status = save ? 'Сохраняем…' : 'Снимаем…';
  taRerenderOne();
  taSend(p).then(function (res) {
    ui.busy = false; ui.status = '';
    if (res && res.status === 200 && res.json && res.json.ok) {
      var j = res.json, v = Math.round(Number(j.version)) || p.expected_version + 1;
      S.attempt = null; S.arm = null; ui.err = '';
      if (save) S.local[id] = { id: id, v: v, c: a, by: String(j.saved_by || c.me), at: String(j.saved_at || ''), size: j.ca_size != null ? Number(j.ca_size) : (p.ca_size != null ? p.ca_size : null), comment: p.comment || '', stale: [], local: true };
      else S.local[id] = { id: id, v: v, gone: true };
      if (window.__paNext && window.__paNext.taRerenderCat) window.__paNext.taRerenderCat();
      taSync(); return;
    }
    if (!res) {
      // Сеть чарту закрыта: открываем запрос ссылкой (openLink), ссылку оставляем во вкладке — скопировать вручную.
      var url = taLinkUrl(p), ol = window.__paNext && window.__paNext.openLink;
      ui.link = { url: url, action: action, opened: false, long: url.length > TA_LINK_MAX };
      if (ol && !ui.link.long) { try { ol(url); ui.link.opened = true; } catch (ignore) { ui.link.opened = false; } }
      ui.err = ''; taRerenderOne(); return;
    }
    ui.err = taError(res);
    var jj = (res && res.json) || {}, dt = jj.detail || {};
    // Версии нет на экране (ещё не выгружена или ЦА сняли): владелец решает сам — с тем же request_id.
    if (res && res.status === 409 && jj.error === 'version_conflict' && dt.current_version != null) ui.over = { action: action, v: Math.round(Number(dt.current_version)) };
    taRerenderOne();
  });
}
function taPanelClick(ev) {
  var b = ev.target && ev.target.closest ? ev.target.closest('[data-ta-panel]') : null;
  if (!b || b.disabled) return;
  var S = taState(), c = taCtx(), act = b.getAttribute('data-ta-panel'), ui = S.ui[c.one] || {};
  if (act === 'copy' && ui.link) { taCopy(ui.link.url, function (ok) { ui.copied = ok; taRerenderOne(); setTimeout(function () { ui.copied = false; taRerenderOne(); }, 2500); }); return; }
  if (act === 'only' || act === 'all') {
    // явный фильтр: условия ЦА отчёта — в строку «Целевая аудитория» пилюлями (или снять их)
    var api = state.taApi, t = taOf(c.one);
    if (!api || (act === 'only' && !t)) return;
    state.draft = act === 'only' ? caCopy(t.c) : caEmpty(); state.applied = caCopy(state.draft);
    if (state.dd) api.openDd(null); else api.render();
    api.emit(); return;
  }
  if (act === 'save') taSubmit('save');
  else if (act === 'over' && ui.over) taSubmit(ui.over.action, ui.over.v);
  else if (act === 'drop') {
    if (S.arm !== c.one) { S.arm = c.one; taRerenderOne(); setTimeout(function () { if (S.arm === c.one) { S.arm = null; taRerenderOne(); } }, 5000); return; }
    taSubmit('deactivate');
  }
}
function taPanelInput(ev) {
  var el = ev.target;
  if (!el || !el.classList || !el.classList.contains('pa-next-ta-comment')) return;
  var c = taCtx();
  if (c.one) taState().comment[c.one] = el.value;
}
function taBind() {
  var S = window.__paNext;
  if (!S) return;
  S.taInfo = taInfo;
  S.taNotify = taSync;
  S.taPanelHtml = taPanelHtml;
  // Клики вкладки — одним делегированием на оболочке (панель пересобирает разметку, обработчики не множатся).
  if (S.shell) {
    if (S.taClickFn) S.shell.removeEventListener('click', S.taClickFn);
    if (S.taInputFn) S.shell.removeEventListener('input', S.taInputFn);
    S.taClickFn = taPanelClick; S.taInputFn = taPanelInput;
    S.shell.addEventListener('click', taPanelClick); S.shell.addEventListener('input', taPanelInput);
  }
}

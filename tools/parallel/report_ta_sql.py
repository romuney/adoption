"""Сохранённая ЦА отчёта (custom CA): секция ta в SQL шапки PA NEXT.

Строка на отчёт с действующей ЦА из prod_proteus.pa_next_ta (нода Helicopter pa_next_ta, раз в 30 минут из журнала
DLH pa_next_ta_event, который пишет n8n-флоу pa_next_ta_save):

  section = 'ta', g = '', k = dashboard_id, parent = JSON {org, spec, stream, hq, it, head, adg, by, at, size, comment},
  n = версия.

Почему в шапке, а не в каталоге. Шапка запрашивается один раз при открытии борда (на неё не действует ни один
кросс-фильтр), каталог — на каждый клик. Секция от фильтров не зависит, а сохранённая версия всё равно появляется
в ClickHouse только после выгрузки ноды; после сохранения интерфейс сразу показывает ответ флоу. В шапке уже есть
все справочники штата (оргструктура, спец, стримы, HQ, IT, AD-группы) — «условие устарело» проверяет браузер по ним,
без лишних чтений штата.

У pa_next_ta свой цикл обновления: нет _pa_next_run и записи в manifest. Ветка добавляется ПОСЛЕ сбора списка таблиц
для проверки версии (build_data.versioned_sql), иначе первая же выгрузка ЦА отключила бы отчёт как «смешанные данные».
argMax по версии — на случай повторной строки отчёта (две реплики, повтор выгрузки): берётся последняя версия.
"""

TA_TABLE = 'prod_proteus.pa_next_ta'

# Значения массивов — строками без NULL и пустых (как ca_*_f в фильтрах). Без «[» и «]» в выражениях (лексер Proteus).
_ARR = "arrayFilter(x -> x != '', arrayMap(x -> toString(ifNull(x, '')), t.{c}))"
_DIMS = ['org', 'spec', 'stream', 'hq', 'it', 'head', 'adg']

TA_BRANCH = (
    "\nUNION ALL\n"
    "{# Сохранённая ЦА отчёта (tools/parallel/report_ta_sql.py): строка на отчёт, n — версия. Не входит в проверку версии. #}\n"
    "SELECT 'ta' AS section, '' AS g, toString(ta.did) AS k, {% call H() %}toJSONString(ta.j){% endcall %} AS parent, toInt64(ta.ver) AS n\n"
    "FROM (\n"
    "  SELECT t.dashboard_id AS did, max(toInt64(t.version)) AS ver,\n"
    "    {% call H() %}argMax(CAST(tuple(" + ', '.join(_ARR.format(c='f_' + d) for d in _DIMS) + ",\n"
    "      toString(ifNull(t.saved_by, '')), toString(t.saved_at), toInt64(ifNull(t.ca_size, 0)), toString(ifNull(t.comment, ''))),\n"
    "      'Tuple(" + ', '.join(d + ' Array(String)' for d in _DIMS) + ", by String, at String, size Int64, comment String)'), toInt64(t.version)){% endcall %} AS j\n"
    "  FROM " + TA_TABLE + " t\n"
    "  GROUP BY t.dashboard_id\n"
    ") AS ta"
)


def add_ta(text, part):
    """ветка ta в конец SQL шапки (до служебного маркера версии); остальные датасеты не меняются"""
    if part != 'head':
        return text
    if TA_TABLE in text:
        raise ValueError('report_ta_sql: секция ta уже есть в исходнике шапки')
    return text.rstrip().rstrip(';') + TA_BRANCH


# ---------- ЦА отчёта как определение ЦА, не фильтр (02.12) ----------
# У отчёта с сохранённой ЦА его ЦА — её состав (MEMSQL: условия × штат, считается в запросе); у остальных — права, как
# было (pa_next_pair_acc / pa_next_dash_ca / pa_next_dash_acl).
# Подмена — везде, где отчёт уже считает «из ЦА / вне ЦА» без сужения зрителей: «Охват ЦА» и колонка «ЦА» каталога,
# сегменты «Кто смотрит», KPI, воронка и ряд охвата панели. ЦА по условиям строки (custom) не меняется.
# Пустая pa_next_ta → ответ прежний (регресс verify_cluster.py).
# Состав ЦА считается здесь же, в ClickHouse: условия pa_next_ta × штат pa_next_staffx (+ pa_next_adg_member) ежедневной
# ноды — по правилам строки «Целевая аудитория» (caset): подразделение берёт и всех ниже, внутри условия — «или», между
# условиями — «и». Получасовая нода выгружает только условия (ноуты не видят таблиц друг друга, 02.12).
# Один раз на запрос — CTE tam (отчёт × логин); остальные места ссылаются на него: текст запроса не растёт (разбор
# Superset растёт с длиной текста, 02.12: шесть копий условия — каталог 0,6 → 2,0 с).
def _arr(c):
    return "arrayFilter(x -> x != '', arrayMap(x -> toString(ifNull(x, '')), " + c + "))"
_OP = "toString(ifNull(s.op, ''))"
MEMSQL = ("SELECT t.did AS did, toString(ifNull(s.login, '')) AS lg FROM (SELECT toInt32(ifNull(dashboard_id, 0)) AS did, "
          + ", ".join("{% call H() %}" + _arr('f_' + d) + "{% endcall %} AS c_" + d for d in ['org', 'spec', 'stream', 'hq', 'it', 'head', 'adg']) + " FROM " + TA_TABLE + ") t"
          " CROSS JOIN prod_proteus.pa_next_staffx s"
          " LEFT JOIN (SELECT toString(ifNull(login, '')) AS glg, groupUniqArray(toString(ifNull(ad_group, ''))) AS gs FROM prod_proteus.pa_next_adg_member GROUP BY glg) g"
          " ON g.glg = toString(ifNull(s.login, ''))"
          " WHERE toString(ifNull(s.login, '')) != ''"
          " AND (empty(t.c_org) OR arrayExists(pz -> " + _OP + " = pz OR startsWith(" + _OP + ", concat(pz, ' › ')), t.c_org))"
          " AND (empty(t.c_spec) OR has(t.c_spec, toString(ifNull(s.sp, ''))))"
          " AND (empty(t.c_stream) OR has(t.c_stream, toString(ifNull(s.st, ''))))"
          " AND (empty(t.c_hq) OR has(t.c_hq, toString(ifNull(s.hqc, ''))))"
          " AND (empty(t.c_it) OR has(t.c_it, toString(ifNull(s.itc, ''))))"
          " AND (empty(t.c_head) OR (has(t.c_head, '1') AND ifNull(s.hdf, 0) = 1) OR (has(t.c_head, 'n') AND ifNull(s.hdf, 0) != 1))"
          " AND (empty(t.c_adg) OR hasAny(t.c_adg, ifNull(g.gs, CAST(array(), 'Array(String)'))))")
TAM_CTE = "  {# Сохранённые ЦА отчётов: отчёт × логин (report_ta_sql.py) #}\n  tam AS (" + MEMSQL + "),\n"
TAIDS = "(SELECT arrayJoin((SELECT groupArray(__x) FROM (SELECT toInt32(ifNull(dashboard_id, 0)) AS __x FROM " + TA_TABLE + "))))"
TAMEM = "(SELECT arrayJoin((SELECT groupArray(__x) FROM (SELECT tuple(did, lg) AS __x FROM tam))))"
PAIRACC = ("(SELECT arrayJoin((SELECT groupArray(__x) FROM (SELECT tuple({% call H() %}toInt32(ifNull(dashboard_id, 0)){% endcall %}, "
           "{% call H() %}toString(ifNull(login, '')){% endcall %}) AS __x FROM prod_proteus.pa_next_pair_acc))))")


def _swap(text, old, new, what):
    if text.count(old) != 1:
        raise ValueError('report_ta_sql: фрагмент «' + what + '» не найден ровно один раз — пересмотреть')
    return text.replace(old, new)


def ta_overlay(text, part):
    """каталог и панель: ЦА отчёта с сохранённой ЦА = её состав (вызывать после сбора таблиц проверки версии)"""
    if part in ('cat', 'one'):
        text = _swap(text, "\nWITH\n", "\nWITH\n" + TAM_CTE, 'CTE tam')
    if part == 'cat':
        # пара «отчёт × логин» из ЦА отчёта: сохранённая ЦА — её состав, иначе права
        acc = "toUInt8((p.did, lower(p.login)) IN " + PAIRACC + ")"
        text = _swap(text, acc, "{% call H() %}toUInt8(if(toInt32(p.did) IN " + TAIDS + ", (toInt32(p.did), lower(p.login)) IN " + TAMEM + ", (p.did, lower(p.login)) IN " + PAIRACC + ")){% endcall %}", 'acc0')
        pair = "(toInt32(ifNull(e.dashboard_id, 0)), lower(toString(e.login)))"
        seg = pair + " {% if segv == 'out' %}NOT {% endif %}IN " + PAIRACC
        text = _swap(text, seg, "{% if segv == 'out' %}NOT {% endif %}if(toInt32(ifNull(e.dashboard_id, 0)) IN " + TAIDS + ", " + pair + " IN " + TAMEM + ", " + pair + " IN " + PAIRACC + ")", 'segv')
        # размер ЦА строки отчёта: сохранённая — состав (и не «почти вся компания»), иначе pa_dash_ca
        isrep = "kd = 1 AND toInt32(ifNull(toInt32OrNull(k0), toInt32(0))) IN " + TAIDS
        text = _swap(text, "{% else %}ifNull(c.ca_n, 0){% endif %}", "{% else %}if(" + isrep + ", toInt64(ifNull(tn.n, 0)), toInt64(ifNull(c.ca_n, 0))){% endif %}", 'ca_n')
        text = _swap(text, "{% else %}ifNull(c.ca_wide, 0){% endif %}", "{% else %}if(" + isrep + ", toInt64(0), toInt64(ifNull(c.ca_wide, 0))){% endif %}", 'ca_wide')
        cj = "    LEFT JOIN prod_proteus.pa_next_dash_ca c ON c.dashboard_id = if(kd = 1, ifNull(toInt32OrNull(k0), toInt32(0)), toInt32(0))\n"
        text = _swap(text, cj, cj + "    LEFT JOIN (SELECT did AS tdid, toUInt64(count()) AS n FROM tam" +
                     " GROUP BY tdid) tn ON tn.tdid = if(kd = 1, ifNull(toInt32OrNull(k0), toInt32(0)), toInt32(0))\n", 'ca join')
        # готовые строки отчётов (без людских условий): «из ЦА заходили» у отчётов с сохранённой ЦА — по её составу.
        # Условия — в WHERE, в агрегате только count(): countIf(… IN …) в подзапросе LEFT JOIN к распределённой таблице на
        # кластере 25.8 падает («Cannot find column», модель 6 шардов); маска — напрямую (длинного периода здесь нет).
        old = "      {%- if WITH_CA %}, {% call H() %}toUInt64(ifNull(a_{{ grain }}, 0)){% endcall %} AS ca_u{% endif %}\n    FROM prod_proteus.pa_next_cat_rep\n"
        new = ("      {%- if WITH_CA %}, if(toInt32(ifNull(dashboard_id, 0)) IN " + TAIDS + ", ifNull(tu.u, 0), {% call H() %}toUInt64(ifNull(a_{{ grain }}, 0)){% endcall %}) AS ca_u{% endif %}\n"
               "    FROM prod_proteus.pa_next_cat_rep\n"
               "    {%- if WITH_CA %}\n"
               "    LEFT JOIN (SELECT toInt32(ifNull(dashboard_id, 0)) AS tdid, toUInt64(count()) AS u FROM prod_proteus.pa_next_pair\n"
               "      WHERE toInt32(ifNull(dashboard_id, 0)) IN " + TAIDS + " AND isNotNull(login){% if excv == '1' %} AND ifNull(own_flg, 0) = 0{% endif %}\n"
               "        AND bitAnd(toUInt64(ifNull(msk_{{ GK }}, 0)), {{ CUR }}) != 0 AND (toInt32(ifNull(dashboard_id, 0)), lower(toString(login))) IN " + TAMEM + "\n"
               "      GROUP BY tdid) tu ON tu.tdid = toInt32(ifNull(dashboard_id, 0))\n"
               "    {%- endif %}\n")
        text = _swap(text, old, new, 'DEF ca_u')
    if part == 'one':
        # логины ЦА области «по правам»: у отчётов с сохранённой ЦА права заменяет её состав
        ok = "dashboard_id IN (SELECT arrayJoin((SELECT groupArray(__x) FROM (SELECT dashboard_id AS __x FROM dash_ok))))"
        old = ("SELECT principal FROM prod_proteus.pa_next_dash_acl WHERE kind = 'user' AND " + ok + "\n        UNION ALL\n"
               "        SELECT m.login FROM prod_proteus.pa_next_adg_member m\n"
               "        WHERE m.ad_group IN (SELECT arrayJoin((SELECT groupArray(__x) FROM (SELECT principal AS __x FROM prod_proteus.pa_next_dash_acl WHERE kind = 'group' AND " + ok + "))))\n{%- endmacro %}")
        nota = " AND toInt32(dashboard_id) NOT IN " + TAIDS
        new = ("SELECT principal FROM prod_proteus.pa_next_dash_acl WHERE kind = 'user' AND " + ok + nota + "\n        UNION ALL\n"
               "        SELECT m.login FROM prod_proteus.pa_next_adg_member m\n"
               "        WHERE m.ad_group IN (SELECT arrayJoin((SELECT groupArray(__x) FROM (SELECT principal AS __x FROM prod_proteus.pa_next_dash_acl WHERE kind = 'group' AND " + ok + nota + "))))\n"
               "        UNION ALL\n"
               "        SELECT lg FROM tam WHERE did IN (SELECT arrayJoin((SELECT groupArray(__x) FROM (SELECT toInt32(dashboard_id) AS __x FROM dash_ok))))\n{%- endmacro %}")
        text = _swap(text, old, new, 'accset')
    return text

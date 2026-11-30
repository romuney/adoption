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

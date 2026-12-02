-- Сохранённая ЦА отчёта: проверка таблицы в ClickHouse (CHaaS) ДО замены SQL шапки (файл 3 поставки pa_next).
-- Выполнить в SQL Lab на базе «Proteus CROSS CHaaS». Новый SQL шапки читает ровно эти колонки.
--
-- Ошибка «Table … doesn't exist» → нода Helicopter pa_next_ta ещё ни разу не выгружала таблицу: запусти её
--   (пустой журнал тоже годится — выгрузится пустая таблица) и повтори. Пока таблицы нет, SQL шапки НЕ менять:
--   без таблицы шапка, а с ней весь отчёт, не откроется.
-- Ошибка «Missing columns …» → имена колонок в ClickHouse другие: пришли текст ошибки целиком.
-- Строк 0 — нормально: ЦА ещё никто не сохранял. Отчёт работает как раньше.
SELECT
  dashboard_id, version, f_org, f_spec, f_stream, f_hq, f_it, f_head, f_adg,
  ca_size, comment, saved_by, saved_at,
  count() OVER (PARTITION BY dashboard_id) AS rows_per_report   -- должно быть 1
FROM prod_proteus.pa_next_ta
ORDER BY saved_at DESC
LIMIT 50
;

-- 2 (02.12). Состав ЦА отчётов: отчёт × логин (нода pa_next_ta раскрывает условия по штату). Нужна ДО замены SQL
-- каталога (5) и панели (7): они читают её. Ошибка «doesn't exist» — запусти обновлённую ноду 1a и повтори.
-- В ЦА отчёта должно быть столько людей, сколько показывала строка «Целевая аудитория» при сохранении (ca_size).
SELECT m.dashboard_id, count() AS people_in_ca, any(t.ca_size) AS ca_size_when_saved
FROM prod_proteus.pa_next_ta_member m
LEFT JOIN prod_proteus.pa_next_ta t ON t.dashboard_id = m.dashboard_id
GROUP BY m.dashboard_id
ORDER BY m.dashboard_id

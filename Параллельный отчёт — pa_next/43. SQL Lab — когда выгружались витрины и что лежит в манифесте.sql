-- PA NEXT: когда сегодня выгружались таблицы pa_next_* и что сейчас в манифесте. Выполнить в SQL Lab (база CHaaS).
-- Зачем: сообщения «Витрины pa_next ещё не опубликованы» / «Обновление витрин не завершено» значат, что в момент
-- запроса манифест был 'loading' (нода выгружала таблицы) или Proteus отдал ответ из кэша, сохранённый в это время.
-- Схему не фильтруем: SQL Lab запрещает имя колонки схемы в запросе (01.12); таблицы pa_next* есть только наши.
-- Сверь окно выгрузки (первая и последняя строки ниже, время московское) со временем, когда отчёт открывали.
SELECT
  table,
  min(toTimeZone(modification_time, 'Europe/Moscow')) AS loaded_from,
  max(toTimeZone(modification_time, 'Europe/Moscow')) AS loaded_to,
  sum(rows) AS rows_on_all_shards,
  (SELECT concat(any(run_id), ' · ', any(state), ' · строк ', toString(count())) FROM prod_proteus.pa_next_manifest) AS manifest_now
FROM clusterAllReplicas('{cluster}', `system`.parts)
WHERE table LIKE 'pa_next%' AND active
  AND modification_time >= now() - INTERVAL 2 DAY
GROUP BY table
ORDER BY loaded_to

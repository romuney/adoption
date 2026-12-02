-- PA NEXT: когда выгружались таблицы pa_next_* и что сейчас в манифесте. SQL Lab, база CHaaS.
-- ДВА запроса: выдели первый и выполни, потом второй. Слово system — в обратных кавычках, как ниже (без них SQL Lab
-- не пускает). Схему не фильтруем: SQL Lab запрещает имя колонки схемы (01.12); таблицы pa_next* есть только наши.
-- Сверь окно выгрузки (время московское) со временем, когда отчёт показывал «витрины не опубликованы».

-- 1. Окно выгрузки по таблицам
SELECT
  table,
  min(toTimeZone(modification_time, 'Europe/Moscow')) AS loaded_from,
  max(toTimeZone(modification_time, 'Europe/Moscow')) AS loaded_to,
  sum(rows) AS rows_on_all_shards
FROM clusterAllReplicas('{cluster}', `system`.parts)
WHERE table LIKE 'pa_next%' AND active
  AND modification_time >= now() - INTERVAL 2 DAY
GROUP BY table
ORDER BY loaded_to;

-- 2. Манифест сейчас: ровно одна строка, state = ready
SELECT run_id, state FROM prod_proteus.pa_next_manifest;

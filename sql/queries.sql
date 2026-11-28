-- Consultas de performance e qualidade de tráfego por publisher.
-- Rodam sobre a tabela `events`, carregada a partir de data/events.csv.
-- O script src/analyze.py executa estas consultas no SQLite.

-- name: performance_por_publisher
-- Cliques, conversões, taxa de conversão e payout de cada publisher.
SELECT
    publisher_id,
    inventory_type,
    COUNT(*)                                              AS cliques,
    SUM(CASE WHEN conversion_time <> '' THEN 1 ELSE 0 END) AS conversoes,
    ROUND(100.0 * SUM(CASE WHEN conversion_time <> '' THEN 1 ELSE 0 END)
          / COUNT(*), 2)                                  AS taxa_conversao_pct,
    ROUND(SUM(payout_brl), 2)                             AS payout_brl
FROM events
GROUP BY publisher_id, inventory_type
ORDER BY payout_brl DESC;

-- name: ctit_suspeito
-- CTIT (click-to-install time) abaixo de 10 segundos indica click injection:
-- nenhum usuário real clica, baixa e abre um app tão rápido.
SELECT
    publisher_id,
    COUNT(*) AS conversoes_ctit_menor_10s
FROM events
WHERE conversion_time <> ''
  AND (julianday(conversion_time) - julianday(click_time)) * 86400 < 10
GROUP BY publisher_id
ORDER BY conversoes_ctit_menor_10s DESC;

-- name: ips_repetidos
-- IPs com 3 ou mais conversões: padrão típico de click farm.
SELECT
    publisher_id,
    ip,
    COUNT(*) AS conversoes
FROM events
WHERE conversion_time <> ''
GROUP BY publisher_id, ip
HAVING COUNT(*) >= 3
ORDER BY conversoes DESC;

-- name: click_ids_duplicados
-- O mesmo click_id aparecendo mais de uma vez indica conversão duplicada.
SELECT
    publisher_id,
    click_id,
    COUNT(*) AS ocorrencias
FROM events
GROUP BY publisher_id, click_id
HAVING COUNT(*) > 1
ORDER BY ocorrencias DESC;

-- name: conversoes_fora_do_geo
-- Conversões de países que não fazem parte da campanha (exemplo: BR e MX).
SELECT
    publisher_id,
    country,
    COUNT(*) AS conversoes
FROM events
WHERE conversion_time <> ''
  AND country NOT IN ('BR', 'MX')
GROUP BY publisher_id, country
ORDER BY conversoes DESC;

-- name: rajadas_de_clique
-- IPs com 10 ou mais cliques no mesmo publisher: padrão de click spamming.
SELECT
    publisher_id,
    ip,
    COUNT(*) AS cliques
FROM events
GROUP BY publisher_id, ip
HAVING COUNT(*) >= 10
ORDER BY cliques DESC;

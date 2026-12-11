-- Which fund product x investor segments have few or no tokenized EU offers?
WITH types(t) AS (VALUES ('MMF'),('BOND_FUND'),('EQUITY_FUND'),('PRIVATE_MARKETS'),('ELTIF')),
     access(a) AS (VALUES ('RETAIL'),('PROFESSIONAL'),('INSTITUTIONAL'))
SELECT  types.t AS instrument_type, access.a AS investor_segment,
        count(i.instrument_id) AS n_existing_products,
        CASE WHEN count(i.instrument_id) = 0 THEN 'open'
             WHEN count(i.instrument_id) <= 2 THEN 'thin'
             ELSE 'crowded' END AS competition
FROM types CROSS JOIN access
LEFT JOIN instruments i
       ON i.product_family = 'FUND'
      AND i.is_eu_eea = 1
      AND i.instrument_type = types.t
      AND (i.investor_access = access.a OR i.investor_access = 'MIXED')
GROUP BY types.t, access.a
ORDER BY n_existing_products DESC, instrument_type, investor_segment;

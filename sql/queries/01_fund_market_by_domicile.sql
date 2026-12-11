-- Where are tokenized funds domiciled, and what share does Luxembourg hold?
SELECT  coalesce(domicile, 'unknown') AS domicile,
        CASE is_eu_eea WHEN 1 THEN 'EU/EEA' WHEN 0 THEN 'non-EU' ELSE 'unknown' END AS region,
        count(*) AS n_products,
        round(100.0 * count(*) / (SELECT count(*) FROM instruments
                                   WHERE product_family = 'FUND'), 1) AS pct_all_funds,
        round(100.0 * count(*) / nullif((SELECT count(*) FROM instruments
                                   WHERE product_family = 'FUND' AND is_eu_eea = 1), 0), 1)
            AS pct_eu_funds,
        group_concat(DISTINCT s.name) AS issuers
FROM instruments i JOIN issuers s ON s.issuer_id = i.issuer_id
WHERE product_family = 'FUND'
GROUP BY domicile
ORDER BY n_products DESC, domicile;

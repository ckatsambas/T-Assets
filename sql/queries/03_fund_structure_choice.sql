-- Native tokenized fund, tokenized share class, or third-party mirror token?
SELECT  structure,
        count(*) AS n_products,
        count(DISTINCT issuer_id) AS n_issuers,
        round(100.0 * count(*) / (SELECT count(*) FROM instruments
                                   WHERE product_family = 'FUND'), 1) AS pct,
        sum(CASE WHEN launch_year >= 2026 THEN 1 ELSE 0 END) AS launched_2026
FROM instruments
WHERE product_family = 'FUND'
GROUP BY structure
ORDER BY n_products DESC;

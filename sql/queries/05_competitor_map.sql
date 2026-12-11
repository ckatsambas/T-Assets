-- Who are the fund competitors, how active are they, and where do they play?
WITH per_issuer AS (
    SELECT  s.name AS issuer, s.issuer_type, s.hq_country,
            count(*) AS n_products,
            min(i.launch_date) AS first_launch,
            group_concat(DISTINCT i.structure) AS structures,
            group_concat(DISTINCT i.domicile) AS domiciles,
            sum(CASE WHEN i.investor_access IN ('RETAIL','MIXED') THEN 1 ELSE 0 END) AS retail_open,
            sum(CASE WHEN i.dlt_type = 'PUBLIC_PERMISSIONLESS' THEN 1 ELSE 0 END) AS on_public_chain
    FROM instruments i JOIN issuers s ON s.issuer_id = i.issuer_id
    WHERE i.product_family = 'FUND'
    GROUP BY s.issuer_id
)
SELECT *, RANK() OVER (ORDER BY n_products DESC, first_launch) AS activity_rank
FROM per_issuer
ORDER BY activity_rank;

-- How fast is the market growing? Launches per year, funds and bonds, with running totals.
WITH per_year AS (
    SELECT launch_year, product_family, count(*) AS n_launches,
           round(sum(CASE WHEN size_scope = 'ISSUE' THEN size_eur_m END), 1) AS bond_issued_eur_m
    FROM instruments
    WHERE launch_year IS NOT NULL
    GROUP BY launch_year, product_family
)
SELECT  launch_year, product_family, n_launches,
        sum(n_launches) OVER (PARTITION BY product_family ORDER BY launch_year
                              ROWS UNBOUNDED PRECEDING) AS cumulative_launches,
        bond_issued_eur_m
FROM per_year
ORDER BY launch_year, product_family;

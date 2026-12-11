-- Who issues digital bonds, how much, and how big is the largest deal?
SELECT  s.issuer_type,
        count(*) AS n_bonds,
        count(DISTINCT s.issuer_id) AS n_issuers,
        round(sum(i.size_eur_m), 1) AS total_eur_m,
        round(max(i.size_eur_m), 1) AS largest_eur_m,
        round(avg(i.size_eur_m), 1) AS avg_eur_m
FROM instruments i JOIN issuers s ON s.issuer_id = i.issuer_id
WHERE i.product_family = 'BOND'
GROUP BY s.issuer_type
ORDER BY total_eur_m DESC;

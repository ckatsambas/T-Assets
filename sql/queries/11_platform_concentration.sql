-- Which tokenization platforms carry the market? (service-provider shortlist)
SELECT  p.name AS platform,
        count(*) AS n_products,
        sum(i.product_family = 'FUND') AS n_funds,
        sum(i.product_family = 'BOND') AS n_bonds,
        round(sum(CASE WHEN i.size_scope IN ('ISSUE','TOKENIZED') THEN i.size_eur_m END), 1)
            AS tokenized_or_issued_eur_m,
        group_concat(DISTINCT s.name) AS clients
FROM instruments i
JOIN platforms p ON p.platform_id = i.platform_id
JOIN issuers s   ON s.issuer_id = i.issuer_id
GROUP BY p.platform_id
ORDER BY n_products DESC, platform;

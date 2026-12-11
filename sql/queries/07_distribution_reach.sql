-- Which markets are tokenized funds passported into?
SELECT  d.country, count(*) AS n_products,
        CASE WHEN d.country IN ('AT','BE','BG','CY','CZ','DE','DK','EE','ES','FI','FR','GR','HR','HU','IE','IS','IT','LI','LT','LU','LV','MT','NL','NO','PL','PT','RO','SE','SI','SK') THEN 'EU/EEA' ELSE 'non-EU' END AS region,
        group_concat(s.name, '; ') AS issuers
FROM instrument_distribution d
JOIN instruments i ON i.instrument_id = d.instrument_id
JOIN issuers s     ON s.issuer_id = i.issuer_id
WHERE i.product_family = 'FUND'
GROUP BY d.country
ORDER BY n_products DESC, d.country;

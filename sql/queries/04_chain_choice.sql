-- Public or private ledgers, and which networks? (funds and bonds)
SELECT  i.product_family,
        coalesce(i.dlt_type, 'not disclosed') AS dlt_type,
        coalesce(n.network, 'not disclosed')  AS network,
        count(DISTINCT i.instrument_id) AS n_products,
        group_concat(DISTINCT s.name) AS issuers
FROM instruments i
JOIN issuers s                  ON s.issuer_id = i.issuer_id
LEFT JOIN instrument_networks n ON n.instrument_id = i.instrument_id
GROUP BY i.product_family, i.dlt_type, n.network
ORDER BY i.product_family DESC, n_products DESC, network;

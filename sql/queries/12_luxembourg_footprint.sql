-- How much of the activity touches Luxembourg (Luxembourg domicile or Luxembourg-based issuer)?
SELECT  product_family,
        count(*) AS n_total,
        sum(domicile = 'LU') AS n_lu_domiciled,
        sum(domicile = 'LU' OR hq_country = 'LU') AS n_lu_domicile_or_seat,
        round(100.0 * sum(domicile = 'LU' OR hq_country = 'LU') / count(*), 1) AS pct_touching_lu,
        round(sum(CASE WHEN (domicile = 'LU' OR hq_country = 'LU') AND size_scope = 'ISSUE'
                       THEN size_eur_m END), 1) AS lu_bond_eur_m
FROM v_instruments
GROUP BY product_family
ORDER BY product_family DESC;

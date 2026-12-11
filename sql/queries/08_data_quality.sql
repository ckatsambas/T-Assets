-- How complete is the database? (method note)
SELECT  product_family,
        count(*) AS n_rows,
        sum(launch_date IS NULL)      AS missing_launch_date,
        sum(domicile IS NULL)         AS missing_domicile,
        sum(dlt_type IS NULL)         AS missing_dlt_type,
        sum(size_eur_m IS NULL)       AS missing_size,
        sum(verified = 'primary')     AS primary_source,
        sum(verified = 'press')       AS press_source,
        sum(verified = 'unverified')  AS unverified,
        round(100.0 * (4 * count(*) - sum(launch_date IS NULL) - sum(domicile IS NULL)
               - sum(dlt_type IS NULL) - sum(size_eur_m IS NULL)) / (4 * count(*)), 1)
               AS completeness_pct
FROM instruments
GROUP BY product_family
ORDER BY product_family DESC;

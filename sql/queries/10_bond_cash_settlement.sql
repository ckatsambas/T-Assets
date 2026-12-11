-- How is the cash leg of digital bonds settled, and is it moving to central bank money?
SELECT  i.launch_year,
        coalesce(b.cash_settlement, 'not disclosed') AS cash_settlement,
        count(*) AS n_bonds,
        round(sum(i.size_eur_m), 1) AS eur_m
FROM instruments i JOIN bond_terms b ON b.instrument_id = i.instrument_id
GROUP BY i.launch_year, b.cash_settlement
ORDER BY i.launch_year, n_bonds DESC;

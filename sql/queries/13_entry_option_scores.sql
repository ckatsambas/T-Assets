-- Which entry route scores best for a mid-sized Luxembourg ManCo?
WITH weighted AS (
    SELECT option_code, option_name,
           round(sum(weight * score), 2) AS weighted_score,
           sum(weight) AS weight_check,
           max(CASE WHEN criterion = 'time_to_market'     THEN score END) AS time_to_market,
           max(CASE WHEN criterion = 'cost'               THEN score END) AS cost,
           max(CASE WHEN criterion = 'regulatory_risk'    THEN score END) AS regulatory_risk,
           max(CASE WHEN criterion = 'differentiation'    THEN score END) AS differentiation,
           max(CASE WHEN criterion = 'distribution_reach' THEN score END) AS distribution_reach,
           max(CASE WHEN criterion = 'range_fit'          THEN score END) AS range_fit
    FROM strategy_options
    GROUP BY option_code, option_name
)
SELECT *, RANK() OVER (ORDER BY weighted_score DESC) AS rank
FROM weighted
ORDER BY rank;

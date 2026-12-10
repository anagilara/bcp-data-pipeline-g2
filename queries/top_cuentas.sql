-- Top 10 de cuentas con mayor monto transaccionado en los últimos 30 días
SELECT cuenta_id, SUM(monto) AS total_transaccionado
FROM transacciones
WHERE fecha >= CURRENT_DATE - INTERVAL '30 days'
GROUP BY cuenta_id
ORDER BY total_transaccionado DESC
LIMIT 10;
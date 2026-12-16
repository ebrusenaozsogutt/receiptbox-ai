# Writes how many receipts each account has saved to infra/receipt_count.txt (read by Claude).
Set-Location (Split-Path -Parent $PSScriptRoot)
$sql = "SELECT u.email, o.source, o.status, count(*) FROM observations o JOIN users u ON u.id = o.user_id WHERE o.source IN ('RECEIPT','EINVOICE_QR') GROUP BY 1,2,3 ORDER BY 1,2,3;"
docker compose -f infra/docker-compose.yml exec -T db psql -U receiptbox -d receiptbox -c $sql *> infra/receipt_count.txt

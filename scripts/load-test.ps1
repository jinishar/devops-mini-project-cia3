# Generates traffic so the Grafana dashboard has data (incl. some 400/404s)
param([string]$Url = "http://localhost:31080", [int]$Seconds = 60)
$end = (Get-Date).AddSeconds($Seconds)
$n = 0
while ((Get-Date) -lt $end) {
    try {
        Invoke-RestMethod "$Url/" | Out-Null
        $t = Invoke-RestMethod "$Url/api/tasks" -Method Post -ContentType "application/json" `
            -Body (@{ title = "task $n" } | ConvertTo-Json)
        Invoke-RestMethod "$Url/api/tasks/$($t.id)" -Method Put -ContentType "application/json" `
            -Body '{"done": true}' | Out-Null
        Invoke-RestMethod "$Url/api/tasks" | Out-Null
        if ($n % 5 -eq 0) { Invoke-RestMethod "$Url/api/tasks/$($t.id)" -Method Delete | Out-Null }
        if ($n % 7 -eq 0) { try { Invoke-RestMethod "$Url/api/tasks/99999" -Method Delete } catch {} }
    } catch { Write-Host "request failed: $_" }
    $n++
}
Write-Host "Sent $($n * 4) requests in $Seconds s"

# Run one tier of one group on Windows until every unit of this shard is done; restart the runner when it dies.
# The runner keeps the machine awake (--keep-awake) while it works.
#   powershell -ExecutionPolicy Bypass -File tools\groups\supervise.ps1 -Group tangent -Tier t1 -Slots 6
param(
    [Parameter(Mandatory = $true)][string]$Group,
    [Parameter(Mandatory = $true)][string]$Tier,
    [string]$Shard = "0/1",
    [int]$Slots = 6,
    [string]$Out = "results_g25"
)
New-Item -ItemType Directory -Force $Out | Out-Null
$log = Join-Path $Out "supervise_${Group}_${Tier}.log"
for ($attempt = 1; $attempt -le 1000; $attempt++) {
    "$(Get-Date -Format s) attempt ${attempt}: start" | Tee-Object -FilePath $log -Append
    uv run python -m tools.groups.run_group run --group $Group --tier $Tier --shard $Shard --slots $Slots --out $Out --keep-awake 2>&1 |
        Tee-Object -FilePath $log -Append
    $code = $LASTEXITCODE
    if ($code -eq 0) {
        "$(Get-Date -Format s) done: nothing left for $Group $Tier shard $Shard" | Tee-Object -FilePath $log -Append
        exit 0
    }
    "$(Get-Date -Format s) runner exit ${code}: restart in 30 s" | Tee-Object -FilePath $log -Append
    Start-Sleep -Seconds 30
}
exit 1

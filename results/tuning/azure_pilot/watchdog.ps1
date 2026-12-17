param([ValidateSet('Verify', 'Cleanup')][string] $Mode = 'Verify')

$ErrorActionPreference = 'Stop'
$pilotId = '__PILOT_ID__'
$groupId = '__GROUP_ID__'
$arm = "https://management.azure.com$groupId"
$identity = Invoke-RestMethod -Method Get -TimeoutSec 20 `
    -Uri ($env:IDENTITY_ENDPOINT + '?resource=https://management.azure.com/') `
    -Headers @{ Metadata = 'True'; 'X-IDENTITY-HEADER' = $env:IDENTITY_HEADER }
$headers = @{ Authorization = ('Bearer ' + $identity.access_token) }
try {
    $group = Invoke-RestMethod -Uri "${arm}?api-version=2021-04-01" -Headers $headers -TimeoutSec 25
} catch {
    if ($_.Exception.Response -and [int]$_.Exception.Response.StatusCode -eq 404) {
        Write-Output 'Pilot group already absent.'
        return
    }
    throw
}
if ($group.id -ine $groupId -or $group.tags.'pilot-id' -cne $pilotId -or $group.tags.purpose -cne 'sparrow-azure-pilot') {
    throw 'Pilot resource group identity or ownership tag mismatch.'
}
$deadline = [datetimeoffset]::Parse($group.tags.'cleanup-after')
if ($Mode -eq 'Verify') {
    $permission = Invoke-RestMethod -Headers $headers -TimeoutSec 25 `
        -Uri "$arm/providers/Microsoft.Authorization/permissions?api-version=2022-04-01"
    $operation = 'Microsoft.Resources/subscriptions/resourceGroups/delete'
    $canDelete = $permission.value | Where-Object {
        $entry = $_
        ($entry.actions | Where-Object { $operation -like $_ }) -and
        -not ($entry.notActions | Where-Object { $operation -like $_ })
    }
    if (-not $canDelete) { throw 'Watchdog lacks permission to delete the pilot group.' }
    Write-Output "VERIFIED pilot ownership, automation identity and cleanup permission. Deadline $deadline"
    return
}
if ([datetimeoffset]::UtcNow -lt $deadline) { throw 'Cleanup schedule executed before the tagged deadline.' }
for ($attempt = 1; $attempt -le 3; $attempt++) {
    try {
        $response = Invoke-WebRequest -UseBasicParsing -Method Delete -Headers $headers `
            -Uri "${arm}?api-version=2021-04-01" -TimeoutSec 45
        Write-Output "Cleanup accepted. HTTP $($response.StatusCode)"
        return
    } catch {
        $status = if ($_.Exception.Response) { [int]$_.Exception.Response.StatusCode } else { 0 }
        if ($status -eq 404) { return }
        if ($status -notin @(0, 409, 429, 500, 502, 503, 504) -or $attempt -eq 3) { throw }
        Start-Sleep -Seconds (10 * $attempt)
    }
}

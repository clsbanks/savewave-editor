# Signs Windows files with Authenticode using a PFX certificate and checks each signature.
# Production builds use SignPath (.github/workflows/windows-release.yml). This helper lets a maintainer sign with a
# code-signing certificate, and lets the signing verification workflow test the same signtool path with a temporary cert.
param(
    [Parameter(Mandatory = $true)][string[]]$Files,
    [Parameter(Mandatory = $true)][string]$PfxPath,
    [Parameter(Mandatory = $true)][string]$PfxPassword,
    [string]$TimestampUrl = "http://timestamp.digicert.com",
    [switch]$NoTimestamp
)

$ErrorActionPreference = "Stop"

function Find-SignTool {
    $cmd = Get-Command signtool.exe -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    foreach ($root in @("${env:ProgramFiles(x86)}\Windows Kits\10\bin", "${env:ProgramFiles}\Windows Kits\10\bin")) {
        if (-not (Test-Path $root)) { continue }
        $found = Get-ChildItem -Path $root -Filter signtool.exe -Recurse -ErrorAction SilentlyContinue |
            Where-Object { $_.FullName -match '\\x64\\' } |
            Sort-Object FullName -Descending |
            Select-Object -First 1
        if ($found) { return $found.FullName }
    }
    throw "signtool.exe was not found"
}

$signtool = Find-SignTool
if (-not (Test-Path $PfxPath)) { throw "certificate file not found: $PfxPath" }

foreach ($file in $Files) {
    if (-not (Test-Path -LiteralPath $file)) { throw "file not found: $file" }
    $signArgs = @("sign", "/fd", "SHA256", "/f", $PfxPath, "/p", $PfxPassword)
    if (-not $NoTimestamp -and $TimestampUrl) {
        $signArgs += @("/tr", $TimestampUrl, "/td", "SHA256")
    }
    $signArgs += $file
    & $signtool @signArgs
    if ($LASTEXITCODE -ne 0) { throw "signtool sign failed for $file" }

    & $signtool verify /pa /v $file
    if ($LASTEXITCODE -ne 0) { throw "signtool verify failed for $file" }

    $sig = Get-AuthenticodeSignature -FilePath $file
    if ($sig.Status -ne "Valid") {
        throw "Authenticode signature is $($sig.Status) for $file"
    }
    Write-Host "verified $file with $($sig.SignerCertificate.Subject) ($($sig.SignerCertificate.Thumbprint))"
}

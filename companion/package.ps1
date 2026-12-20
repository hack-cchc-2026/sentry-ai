# Build an isolated, unsigned test distribution. Supply a verified Python x64
# embedded runtime and dependencies for that exact Python version.
param(
    [Parameter(Mandatory)][string]$Binaries,
    [Parameter(Mandatory)][string]$Runtime,
    [Parameter(Mandatory)][string]$Dependencies,
    [Parameter(Mandatory)][string]$WebViewLicense,
    [Parameter(Mandatory)][string]$Destination
)
$ErrorActionPreference = 'Stop'
$repo = Split-Path $PSScriptRoot
if (Test-Path -LiteralPath $Destination) { throw 'Use a fresh output directory.' }
$dest = (New-Item -ItemType Directory -Path $Destination).FullName
$root = Join-Path $dest 'SENTRY'
New-Item -ItemType Directory "$root\companion","$root\field","$root\phone","$root\previews","$root\deps" | Out-Null
foreach ($file in 'python.exe','python312.dll') {
    $signature = Get-AuthenticodeSignature -LiteralPath (Join-Path $Runtime $file)
    if ($signature.Status -ne 'Valid' -or $signature.SignerCertificate.Subject -notlike 'CN=Python Software Foundation,*') {
        throw 'Verify the Python 3.12 embedded runtime before packaging.'
    }
}
Copy-Item -LiteralPath $Runtime -Destination "$root\runtime" -Recurse
Copy-Item "$Dependencies\ezdxf*","$Dependencies\fonttools*","$Dependencies\pyparsing*","$Dependencies\numpy*","$Dependencies\typing_extensions*" "$root\deps" -Recurse
Copy-Item -LiteralPath $WebViewLicense -Destination "$root\WebView2-LICENSE.txt"
Copy-Item "$repo\phone\dist" "$root\phone" -Recurse
Copy-Item "$repo\previews\sentry-frontend" "$root\previews" -Recurse -Exclude '*.py','*.cjs','*.md'
Copy-Item "$repo\field\*.js","$repo\field\*.html" "$root\field"
foreach ($part in 'server','field','core_link','budget','wall','floor','workspace','assistant_local') {
    Copy-Item "$repo\field\$part.py" "$root\field"
}
foreach ($part in 'smoke.py','browser_check.py','mock_api.py','desktop.py','desktop.html','account.html','scales.js','fixture.sql','WINDOWS-TEST.md') {
    Copy-Item "$PSScriptRoot\$part" "$root\companion"
}
Copy-Item "$Binaries\SentryDesktop.exe" "$root\companion"
Copy-Item "$Binaries\sentry_companion.exe" "$root\companion\SentryCompanion.exe"
$hash = (Get-FileHash "$root\companion\SentryCompanion.exe").Hash.ToLowerInvariant()
Set-Content "$root\companion\SHA256.txt" "$hash  SentryCompanion.exe" -Encoding ascii
Add-Type -AssemblyName System.IO.Compression.FileSystem
$zip = "$dest\SENTRY-local.zip"
[IO.Compression.ZipFile]::CreateFromDirectory($root,$zip)
$checksum = "$dest\package.sha256"
Set-Content $checksum (Get-FileHash $zip).Hash -Encoding ascii
$installer = "$dest\SENTRY-Setup-x64.exe"
& "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319\csc.exe" /nologo /target:winexe /platform:x64 /optimize+ /codepage:65001 "/out:$installer" "/resource:$zip,package.zip" "/resource:$checksum,sha256.txt" /reference:System.IO.Compression.dll /reference:System.IO.Compression.FileSystem.dll /reference:System.Windows.Forms.dll "$PSScriptRoot\Setup.cs"
if ($LASTEXITCODE) { throw 'Installer build failed' }
Get-FileHash $installer,$zip,"$root\companion\SentryDesktop.exe","$root\companion\SentryCompanion.exe" | Format-List

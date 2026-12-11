param(
    [string]$ResourceDirectory = (Join-Path $PSScriptRoot 'resources'),
    [string]$Output = (Join-Path (Split-Path $PSScriptRoot -Parent) 'dist\DirtTown-Komplettpaket-1.3.2-Setup.exe')
)
$ErrorActionPreference = 'Stop'
foreach ($resource in @('Payload.zip','ModManifest.json','LIESMICH.txt','Sources.zip','Aenderungen.json')) {
    if (-not (Test-Path -LiteralPath (Join-Path $ResourceDirectory $resource))) { throw "Missing resource: $resource (see BUILD.md)" }
}
New-Item -ItemType Directory -Force -Path (Split-Path $Output -Parent) | Out-Null
$compiler = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
$arguments = @('/nologo','/target:winexe','/platform:x64','/optimize+','/warn:4','/codepage:65001',('/out:' + $Output),
    ('/win32manifest:' + (Join-Path $PSScriptRoot 'app.manifest')),
    '/reference:System.dll','/reference:System.Core.dll','/reference:System.Drawing.dll',
    '/reference:System.Windows.Forms.dll','/reference:System.Web.Extensions.dll',
    '/reference:System.IO.Compression.dll','/reference:System.IO.Compression.FileSystem.dll')
foreach ($resource in @('Payload.zip','ModManifest.json','LIESMICH.txt','Sources.zip','Aenderungen.json')) {
    $arguments += '/resource:' + (Join-Path $ResourceDirectory $resource) + ',' + $resource
}
$arguments += (Join-Path $PSScriptRoot 'Setup.cs'), (Join-Path $PSScriptRoot 'InstallerTests.cs')
& $compiler @arguments
if ($LASTEXITCODE -ne 0) { throw 'Compilation failed.' }

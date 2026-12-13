$ErrorActionPreference='Stop'
$root=Join-Path $env:RUNNER_TEMP 'OnlyDozer141'
New-Item -ItemType Directory -Force $root|Out-Null
$rsa=[Security.Cryptography.RSA]::Create(4096)
$key=@{n=[Convert]::ToHexString($rsa.ExportParameters($false).Modulus);run=$env:GITHUB_RUN_ID;root=$root}|ConvertTo-Json -Compress
$body=@{message='Public key for protected dozer build input';branch='codex/dozer-only-141';content=[Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($key))}
$old=gh api 'repos/Raicoon/DirtTown-Fahrzeug-Modpack/contents/development/dozer-only-key.json?ref=codex%2Fdozer-only-141' 2>$null
if($LASTEXITCODE -eq 0){$body.sha=($old|ConvertFrom-Json).sha}
$body|ConvertTo-Json -Compress|gh api --method PUT repos/Raicoon/DirtTown-Fahrzeug-Modpack/contents/development/dozer-only-key.json --input -|Out-Null
if($LASTEXITCODE -ne 0){throw 'Key report failed'}
$deadline=[DateTime]::UtcNow.AddMinutes(20);$received=$false
while([DateTime]::UtcNow -lt $deadline) {
 $raw=gh api 'repos/Raicoon/DirtTown-Fahrzeug-Modpack/contents/development/dozer-only-input.json?ref=codex%2Fdozer-only-141' 2>$null
 if($LASTEXITCODE -eq 0) {
  $outer=$raw|ConvertFrom-Json;$envp=[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($outer.content))|ConvertFrom-Json
  if("$($envp.run)" -ne "$env:GITHUB_RUN_ID"){Start-Sleep -Seconds 10;continue}
  $stream=[IO.MemoryStream]::new()
  foreach($chunk in $envp.chunks){$part=$rsa.Decrypt([Convert]::FromBase64String($chunk),[Security.Cryptography.RSAEncryptionPadding]::OaepSHA256);$stream.Write($part,0,$part.Length)}
  $bundle=[Text.Encoding]::UTF8.GetString($stream.ToArray())|ConvertFrom-Json
  foreach($f in $bundle.helpers){if($f.name -notin @('library_file_transfer.py','library_hosted_apps.py')){throw 'Unexpected helper'};[IO.File]::WriteAllText((Join-Path $root $f.name),$f.content,[Text.UTF8Encoding]::new($false))}
  [IO.File]::WriteAllText((Join-Path $root 'input.json'),($bundle|ConvertTo-Json -Depth 30),[Text.UTF8Encoding]::new($false))
  $received=$true;break
 }
 Start-Sleep -Seconds 10
}
$rsa.Dispose()
if(-not $received){throw 'No protected input'}
python -u development/Build-Dozer-Only-141.py
if($LASTEXITCODE -ne 0){throw 'Dozer build validation failed'}

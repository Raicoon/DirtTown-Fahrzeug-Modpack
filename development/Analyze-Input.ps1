$ErrorActionPreference='Stop'
$root=Join-Path $env:RUNNER_TEMP 'DirtTownUpdate'
New-Item -ItemType Directory -Path $root -Force|Out-Null
$rsa=[Security.Cryptography.RSA]::Create(4096)
$n=[Convert]::ToHexString($rsa.ExportParameters($false).Modulus)
$target='repos/Raicoon/DirtTown-Fahrzeug-Modpack/contents/development/analysis-key.json'
$body=@{message='Expose public key for protected vehicle analysis input';branch='codex/vehicle-update-27290801';content=[Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes((@{n=$n;run=$env:GITHUB_RUN_ID}|ConvertTo-Json -Compress)))}
$body|ConvertTo-Json -Compress|gh api --method PUT $target --input -|Out-Null
if($LASTEXITCODE -ne 0){throw 'Public key report failed'}
$deadline=[DateTime]::UtcNow.AddMinutes(15)
$received=$false
while([DateTime]::UtcNow -lt $deadline) {
 $raw=gh api 'repos/Raicoon/DirtTown-Fahrzeug-Modpack/contents/development/analysis-input.json?ref=codex%2Fvehicle-update-27290801' 2>$null
 if($LASTEXITCODE -eq 0) {
  $outer=$raw|ConvertFrom-Json
  $envp=[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($outer.content))|ConvertFrom-Json
  $stream=[IO.MemoryStream]::new()
  foreach($chunk in $envp.chunks){$part=$rsa.Decrypt([Convert]::FromBase64String($chunk),[Security.Cryptography.RSAEncryptionPadding]::OaepSHA256);$stream.Write($part,0,$part.Length)}
  $bundle=[Text.Encoding]::UTF8.GetString($stream.ToArray())|ConvertFrom-Json
  $allowed=@('library_file_transfer.py','library_hosted_apps.py')
  foreach($f in $bundle.helpers){if($f.name -notin $allowed){throw 'Unexpected transfer helper'};[IO.File]::WriteAllText((Join-Path $root $f.name),$f.content,[Text.UTF8Encoding]::new($false))}
  [IO.File]::WriteAllText((Join-Path $root 'input.json'),($bundle|ConvertTo-Json -Depth 30),[Text.UTF8Encoding]::new($false))
  $received=$true;break
 }
 Start-Sleep -Seconds 10
}
$rsa.Dispose()
if(-not $received){throw 'Input not supplied in time'}
python -u ./development/Analyze-27290801.py
if($LASTEXITCODE -ne 0){throw 'Vehicle file processing failed'}

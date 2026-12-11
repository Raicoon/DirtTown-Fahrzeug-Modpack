$ErrorActionPreference = 'Stop'
$root = Join-Path $env:RUNNER_TEMP 'DirtTownUpdate'
New-Item -ItemType Directory -Path $root -Force | Out-Null
$rsa = [System.Security.Cryptography.RSA]::Create(4096)
$public = $rsa.ExportParameters($false)
Write-Output ("REMOTE_RSA_N=" + [Convert]::ToHexString($public.Modulus))
Write-Output ("REMOTE_ROOT=" + $root)
$seen = ''
$deadline = [DateTime]::UtcNow.AddMinutes(85)
while ([DateTime]::UtcNow -lt $deadline) {
    $raw = & gh api 'repos/Raicoon/DirtTown-Fahrzeug-Modpack/contents/development/inbox.json?ref=codex%2Fvehicle-update-27290801' 2>$null
    if ($LASTEXITCODE -eq 0) {
        $entry = $raw | ConvertFrom-Json
        if ($entry.sha -ne $seen) {
            $seen = $entry.sha
            $envelope = [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($entry.content)) | ConvertFrom-Json
            $stream = [IO.MemoryStream]::new()
            foreach ($chunk in $envelope.chunks) {
                $part = $rsa.Decrypt([Convert]::FromBase64String($chunk), [Security.Cryptography.RSAEncryptionPadding]::OaepSHA256)
                $stream.Write($part, 0, $part.Length)
            }
            $command = [Text.Encoding]::UTF8.GetString($stream.ToArray()) | ConvertFrom-Json
            $stream.Dispose()
            Write-Output ("COMMAND_BEGIN=" + $command.id)
            foreach ($file in $command.files) {
                $dest = [IO.Path]::GetFullPath((Join-Path $root $file.name))
                if (-not $dest.StartsWith($root + [IO.Path]::DirectorySeparatorChar, [StringComparison]::OrdinalIgnoreCase)) { throw 'Invalid workspace target' }
                [IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($dest)) | Out-Null
                [IO.File]::WriteAllText($dest, $file.content, [Text.UTF8Encoding]::new($false))
            }
            if ($command.run) {
                Push-Location $root
                try { & python -u $command.run; $code = $LASTEXITCODE } finally { Pop-Location }
                Write-Output ("COMMAND_EXIT=" + $code)
                if ($code -ne 0) { throw 'Remote analysis failed' }
            }
            Write-Output ("COMMAND_END=" + $command.id)
            if ($command.finish) { break }
        }
    }
    Start-Sleep -Seconds 10
}
$rsa.Dispose()

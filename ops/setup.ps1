# Makes this installation safe to use. Run it once, and again when the address of this computer changed:
#   powershell -ExecutionPolicy Bypass -File ops\setup.ps1
# It writes .env with random secrets (existing ones stay), makes the https certificate and restarts the system.
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
$envFile = if ($env:COMPOSE_ENV_FILES) { $env:COMPOSE_ENV_FILES } else { Join-Path (Get-Location) '.env' }
$utf8 = New-Object System.Text.UTF8Encoding($false)

function New-Secret {
    $signs = 'ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz23456789'
    $rng = [Security.Cryptography.RandomNumberGenerator]::Create()
    $byte = New-Object byte[] 1
    $text = New-Object Text.StringBuilder
    while ($text.Length -lt 48) {
        $rng.GetBytes($byte)
        if ($byte[0] -lt 228) { [void]$text.Append($signs[$byte[0] % 57]) }   # 228 = 4 x 57, so every sign is equally likely
    }
    $text.ToString()
}
function Test-Ok([string]$what) { if ($LASTEXITCODE -ne 0) { Write-Host "Stopped: $what"; exit 1 } }

if (Test-Path $envFile) { $lines = @([IO.File]::ReadAllLines($envFile)) } else { $lines = @('# Secrets of this installation. Keep a copy in a safe place, never in git.') }
$made = @()
foreach ($name in 'POSTGRES_PASSWORD', 'APP_DB_PASSWORD', 'MINIO_ROOT_PASSWORD', 'JWT_SECRET_KEY', 'DATA_ENCRYPTION_KEY', 'MESSAGING_SECRET_KEY', 'BACKUP_KEY') {
    $line = $lines | Where-Object { $_ -match "^$name=" } | Select-Object -Last 1
    $value = if ($line) { $line.Substring($name.Length + 1).Trim().Trim('"') } else { '' }
    if ($value -and $value -notmatch '^change_me') { continue }
    # Message keys that were saved with an earlier JWT_SECRET_KEY could not be read any more
    if ($name -eq 'MESSAGING_SECRET_KEY' -and $made -notcontains 'JWT_SECRET_KEY') { continue }
    $lines = @($lines | Where-Object { $_ -notmatch "^$name=" }) + "$name=$(New-Secret)"
    $made += $name
}
if ($made) {
    # The database keeps its password inside, so it changes first. Without a running database the new one is set at its first start.
    if ($made -contains 'POSTGRES_PASSWORD' -or $made -contains 'JWT_SECRET_KEY') {
        $env:POSTGRES_PASSWORD = 'not-used-here'; $env:MINIO_ROOT_PASSWORD = 'not-used-here'; $env:JWT_SECRET_KEY = 'not-used-here'; $env:APP_DB_PASSWORD = 'not-used-here'; $env:DATA_ENCRYPTION_KEY = 'not-used-here'; $env:BACKUP_KEY = 'not-used-here'
        $running = docker compose ps -q postgres
        $volume = docker volume ls -q --filter "name=^$(((docker compose config --format json | Out-String) | ConvertFrom-Json).volumes.pg_data.name)$"
        if ($volume -and -not $running) { Write-Host 'The database is stopped. Start it first: docker compose start postgres'; exit 1 }
        if ($running) {
            # Nobody stays signed in from before
            if ($made -contains 'JWT_SECRET_KEY') {
                "update sessions set state = 'REVOKED' where state = 'ACTIVE';" | docker compose exec -T postgres sh -c 'psql -q -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
                Test-Ok 'the earlier sessions could not be ended. Nothing else was changed.'
            }
            if ($made -contains 'POSTGRES_PASSWORD') {
                $new = ($lines | Where-Object { $_ -match '^POSTGRES_PASSWORD=' }).Substring(18)
                "\set ON_ERROR_STOP 1`nalter role :""u"" password '$new';" | docker compose exec -T postgres sh -c 'psql -q -v u="$POSTGRES_USER" -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
                Test-Ok 'the database password could not be changed.'
            }
        }
        Remove-Item Env:POSTGRES_PASSWORD, Env:MINIO_ROOT_PASSWORD, Env:JWT_SECRET_KEY, Env:APP_DB_PASSWORD, Env:DATA_ENCRYPTION_KEY, Env:BACKUP_KEY
    }
    [IO.File]::WriteAllLines($envFile, [string[]]$lines, $utf8)
    Write-Host "New secrets saved in ${envFile}: $($made -join ', ')"
}

# Another program may use a usual port. The choice is kept, so the address of the system stays the same.
$used = @(Get-NetTCPConnection -State Listen | ForEach-Object { $_.LocalPort })
foreach ($p in @(@('NGINX_PORT', 8080, 'nginx', 80), @('HTTPS_PORT', 8443, 'nginx', 443), @('POSTGRES_PORT', 5432, 'postgres', 5432))) {
    if ([Environment]::GetEnvironmentVariable($p[0]) -or (@([IO.File]::ReadAllLines($envFile)) -match "^$($p[0])=\d")) { continue }
    $port = $p[1]
    # A system that is running already keeps its port
    $own = if (docker compose ps -q $p[2]) { docker compose port $p[2] $p[3] } else { '' }
    if ("$own" -match ':(\d+)$' -and $Matches[1] -ne '0') { $port = [int]$Matches[1] } else { while ($used -contains $port) { $port++ } }
    $used += $port
    $rest = @([IO.File]::ReadAllLines($envFile) | Where-Object { $_ -notmatch "^$($p[0])=" })
    [IO.File]::WriteAllLines($envFile, [string[]]($rest + "$($p[0])=$port"), $utf8)
}

docker compose --progress quiet build
Test-Ok 'the build failed.'

# The addresses under which other devices reach this computer. Virtual networks of Docker and WSL are left out.
$addresses = @(Get-NetIPAddress -AddressFamily IPv4 | Where-Object {
    $_.InterfaceAlias -notmatch 'vEthernet|WSL|Loopback|VirtualBox|VMware' -and $_.AddressState -eq 'Preferred' -and
    $_.IPAddress -match '^(10\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.)' } | ForEach-Object { $_.IPAddress })
$computer = $env:COMPUTERNAME.ToLower()
$certs = if ($env:CERT_FOLDER) { $env:CERT_FOLDER } else { Join-Path (Get-Location) 'nginx\certs' }
[void](New-Item -ItemType Directory -Force $certs)
docker compose --progress quiet run --rm -T --interactive=false --no-deps --user root -v "${certs}:/certs" backend python -m app.make_certificate /certs $computer "$computer.local" @addresses
Test-Ok 'the certificate could not be made.'

# Tables, row-level security and the password of the application, by the owner of the database
docker compose --progress quiet up -d --wait postgres
docker compose --progress quiet run --rm -T --interactive=false prepare
Test-Ok 'the database could not be prepared.'
docker compose --progress quiet up -d
Test-Ok 'the system did not start. See: docker compose ps'
docker compose --progress quiet restart nginx
$http = (docker compose port nginx 80).Split(':')[-1]; $https = (docker compose port nginx 443).Split(':')[-1]
Write-Host "`nReady.`n  On this computer: http://localhost:$http"
foreach ($a in $addresses) { Write-Host "  On other devices: https://${a}:$https   (certificate, once per device: https://${a}:$https/certificate.crt)" }
if ($made -contains 'BACKUP_KEY') {
    Write-Host "`n  IMPORTANT: the backups are encrypted with the new BACKUP_KEY in ${envFile}."
    Write-Host '  Copy that file now to a safe place that is NOT on this computer and NOT with the backups.'
    Write-Host '  If this computer is lost and the key with it, no backup can be restored.'
    Write-Host '  Backups of another installation need its key: enter it there as BACKUP_PREVIOUS_KEY.'
}
Write-Host "  First administrator password: docker compose exec backend python -m app.set_password admin"

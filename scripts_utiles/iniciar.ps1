$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
$envPath = Join-Path $projectRoot ".env"

function New-SecretValue([int]$byteCount) {
    $bytes = New-Object byte[] $byteCount
    $generator = [Security.Cryptography.RandomNumberGenerator]::Create()
    try {
        $generator.GetBytes($bytes)
    }
    finally {
        $generator.Dispose()
    }
    return [Convert]::ToBase64String($bytes).TrimEnd("=").Replace("+", "-").Replace("/", "_")
}

if (-not (Test-Path $envPath)) {
    $envContents = @(
        "POSTGRES_ADMIN_USER=postgres"
        "POSTGRES_APP_USER=bancandino_app"
        "POSTGRES_DB=bancandino_prod"
        "POSTGRES_HOST=db"
        "POSTGRES_PORT=5432"
        "POSTGRES_ADMIN_PASSWORD=$(New-SecretValue 32)"
        "POSTGRES_APP_PASSWORD=$(New-SecretValue 32)"
        "JWT_SECRET=$(New-SecretValue 48)"
        "BANK_OPERATOR_USERNAME=cashier"
        "BANK_OPERATOR_PASSWORD=$(New-SecretValue 32)"
    ) -join "`n"
    [IO.File]::WriteAllText($envPath, "$envContents`n", [Text.Encoding]::ASCII)
}

$configuration = @{}
Get-Content $envPath | ForEach-Object {
    if ($_ -match '^\s*([^#\s=]+)\s*=(.*)$') {
        $configuration[$matches[1]] = $matches[2].Trim()
    }
}
$defaultSettings = @{
    POSTGRES_ADMIN_USER = "postgres"
    POSTGRES_APP_USER = "bancandino_app"
    POSTGRES_DB = "bancandino_prod"
}
$settingsToAdd = @()
foreach ($setting in $defaultSettings.Keys) {
    if (-not $configuration.ContainsKey($setting) -or -not $configuration[$setting]) {
        $configuration[$setting] = $defaultSettings[$setting]
        $settingsToAdd += "$setting=$($defaultSettings[$setting])"
    }
}
if ($settingsToAdd.Count -gt 0) {
    $settingsText = "`n" + ($settingsToAdd -join "`n") + "`n"
    [IO.File]::AppendAllText($envPath, $settingsText, [Text.Encoding]::ASCII)
}
$adminUser = $configuration["POSTGRES_ADMIN_USER"]
$appUser = $configuration["POSTGRES_APP_USER"]
$databaseName = $configuration["POSTGRES_DB"]

Push-Location $projectRoot
try {
    docker compose up -d db
    if ($LASTEXITCODE -ne 0) {
        throw "No se pudo iniciar PostgreSQL"
    }

    $deadline = (Get-Date).AddMinutes(2)
    do {
        $databaseId = docker compose ps -q db
        if ($LASTEXITCODE -ne 0 -or -not $databaseId) {
            throw "No se encontró el contenedor de PostgreSQL"
        }
        $databaseHealth = docker inspect --format "{{.State.Health.Status}}" $databaseId
        if ($databaseHealth -eq "healthy") {
            $applicationRole = docker compose exec -T db psql -U $adminUser -d $databaseName -v "app_user=$appUser" -Atc "SELECT 1 FROM pg_roles WHERE rolname = :'app_user'"
            if ($LASTEXITCODE -eq 0 -and $applicationRole.Trim() -eq "1") {
                break
            }
        }
        $databaseState = docker inspect --format "{{.State.Status}}" $databaseId
        if ($databaseState -eq "exited") {
            docker compose logs --tail 50 db
            throw "PostgreSQL terminó durante el arranque"
        }
        Start-Sleep -Seconds 3
    } while ((Get-Date) -lt $deadline)

    if ($databaseHealth -ne "healthy") {
        docker compose logs --tail 50 db
        throw "PostgreSQL no alcanzó el estado healthy"
    }

    $credentialRotation = @'
\getenv admin_password POSTGRES_PASSWORD
\getenv app_password POSTGRES_APP_PASSWORD
\getenv admin_user POSTGRES_USER
\getenv app_user POSTGRES_APP_USER
ALTER ROLE :"admin_user" PASSWORD :'admin_password';
ALTER ROLE :"app_user" PASSWORD :'app_password';
'@
    $credentialRotation | docker compose exec -T db psql -U $adminUser -d $databaseName -v ON_ERROR_STOP=1
    if ($LASTEXITCODE -ne 0) {
        throw "No se pudieron aplicar las credenciales locales a PostgreSQL"
    }

    docker compose up --build -d
    if ($LASTEXITCODE -ne 0) {
        throw "docker compose no pudo iniciar los servicios"
    }
}
finally {
    Pop-Location
}

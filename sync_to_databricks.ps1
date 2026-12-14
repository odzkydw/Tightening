# PowerShell script to sync TN_AI.py to Databricks
# Usage: .\sync_to_databricks.ps1 -DatabricksHost "https://..." -Token "dapi..." -Path "/Users/..."

param(
    [Parameter(Mandatory=$true)]
    [string]$DatabricksHost,
    
    [Parameter(Mandatory=$true)]
    [string]$Token,
    
    [Parameter(Mandatory=$false)]
    [string]$SourceFile = "TN_AI.py",
    
    [Parameter(Mandatory=$false)]
    [string]$TargetPath = "/Users/me@example.com/Tightening/TN_AI"
)

$ErrorActionPreference = "Stop"

Write-Host "================================" -ForegroundColor Cyan
Write-Host "Databricks File Sync (PowerShell)" -ForegroundColor Cyan
Write-Host "================================" -ForegroundColor Cyan

# Normalize host URL
if (-not $DatabricksHost.StartsWith("https://")) {
    $DatabricksHost = "https://$DatabricksHost"
}
$DatabricksHost = $DatabricksHost.TrimEnd("/")

# Check if source file exists
if (-not (Test-Path $SourceFile)) {
    Write-Host "❌ Error: Source file not found: $SourceFile" -ForegroundColor Red
    exit 1
}

# Read file content
$FileContent = Get-Content $SourceFile -Raw -Encoding UTF8

# Encode to base64
$Bytes = [System.Text.Encoding]::UTF8.GetBytes($FileContent)
$EncodedContent = [Convert]::ToBase64String($Bytes)

# Prepare headers
$Headers = @{
    "Authorization" = "Bearer $Token"
    "Content-Type" = "application/json"
}

# Prepare API endpoint
$ApiUrl = "$DatabricksHost/api/2.0/workspace/import"

# Prepare body
$Body = @{
    path = $TargetPath
    format = "SOURCE"
    language = "PYTHON"
    overwrite = $true
    content = $EncodedContent
} | ConvertTo-Json

Write-Host "📤 Uploading $SourceFile to $TargetPath..."
Write-Host "   Host: $DatabricksHost" -ForegroundColor Gray
Write-Host "   Target: $TargetPath" -ForegroundColor Gray

try {
    $Response = Invoke-RestMethod -Uri $ApiUrl -Method Post -Headers $Headers -Body $Body -TimeoutSec 30
    
    Write-Host "✅ Successfully uploaded to Databricks!" -ForegroundColor Green
    Write-Host "   Path: $TargetPath" -ForegroundColor Green
    exit 0
}
catch {
    Write-Host "❌ Upload failed: $_" -ForegroundColor Red
    if ($_.Exception.Response) {
        Write-Host "   Status: $($_.Exception.Response.StatusCode)" -ForegroundColor Red
    }
    exit 1
}

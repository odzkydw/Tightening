# PowerShell script to deploy Databricks bundle to your workspace
# Prerequisites: databricks-cli installed and configured

param(
    [Parameter(Mandatory=$true)]
    [ValidateSet("dev", "prod")]
    [string]$Environment = "dev",
    
    [Parameter(Mandatory=$false)]
    [string]$DatabricksHost,
    
    [Parameter(Mandatory=$false)]
    [string]$DatabricksToken,
    
    [Parameter(Mandatory=$false)]
    [string]$RootPath
)

$ErrorActionPreference = "Stop"

Write-Host "=====================================" -ForegroundColor Cyan
Write-Host "Databricks Bundle Deployment" -ForegroundColor Cyan
Write-Host "=====================================" -ForegroundColor Cyan
Write-Host "Environment: $Environment" -ForegroundColor Yellow

# Set environment variables if provided
if ($DatabricksHost) {
    $env:DATABRICKS_HOST = $DatabricksHost
}

if ($DatabricksToken) {
    $env:DATABRICKS_TOKEN = $DatabricksToken
}

if ($RootPath) {
    $env:DATABRICKS_ROOT_PATH = $RootPath
}

# Verify required tools
Write-Host "`nChecking prerequisites..." -ForegroundColor Gray
$tools = @("databricks", "git")
foreach ($tool in $tools) {
    try {
        $version = & $tool --version 2>&1
        Write-Host "✓ $tool is installed: $version" -ForegroundColor Green
    }
    catch {
        Write-Host "❌ $tool is not installed or not in PATH" -ForegroundColor Red
        Write-Host "  Install: https://docs.databricks.com/en/dev-tools/cli/" -ForegroundColor Yellow
        exit 1
    }
}

# Verify Databricks connectivity
Write-Host "`nVerifying Databricks connectivity..." -ForegroundColor Gray
try {
    $whoami = databricks current-user get
    Write-Host "✓ Connected to Databricks workspace" -ForegroundColor Green
    Write-Host "  User: $($whoami.user_name)" -ForegroundColor Gray
}
catch {
    Write-Host "❌ Cannot connect to Databricks" -ForegroundColor Red
    Write-Host "  Error: $_" -ForegroundColor Red
    exit 1
}

# Deploy bundle
Write-Host "`nDeploying bundle to $Environment..." -ForegroundColor Gray

try {
    # Validate bundle configuration
    Write-Host "Validating bundle configuration..." -ForegroundColor Gray
    & databricks bundle validate --config-file databricks.yml
    Write-Host "✓ Bundle configuration is valid" -ForegroundColor Green
    
    # Deploy
    Write-Host "Deploying bundle..." -ForegroundColor Gray
    & databricks bundle deploy --config-file databricks.yml --target $Environment
    Write-Host "✓ Bundle deployed successfully" -ForegroundColor Green
    
    # Show deployment summary
    Write-Host "`n" -ForegroundColor Gray
    Write-Host "=====================================" -ForegroundColor Green
    Write-Host "Deployment Complete" -ForegroundColor Green
    Write-Host "=====================================" -ForegroundColor Green
    Write-Host ""
    Write-Host "Bundle: tightening-anomaly-detection" -ForegroundColor White
    Write-Host "Environment: $Environment" -ForegroundColor White
    Write-Host ""
    Write-Host "Next steps:" -ForegroundColor Cyan
    Write-Host "1. Navigate to your Databricks workspace" -ForegroundColor Gray
    Write-Host "2. Go to Workflows -> Jobs" -ForegroundColor Gray
    Write-Host "3. Find job: tightening-anomaly-detection-job" -ForegroundColor Gray
    Write-Host "4. Test run or configure schedule" -ForegroundColor Gray
    Write-Host ""
}
catch {
    Write-Host "❌ Deployment failed" -ForegroundColor Red
    Write-Host "  Error: $_" -ForegroundColor Red
    exit 1
}

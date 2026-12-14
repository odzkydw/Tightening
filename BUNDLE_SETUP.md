# Databricks Bundle Setup Guide

This guide walks you through setting up the Tightening Anomaly Detection bundle in Databricks.

## Prerequisites

1. **Databricks Workspace**: An active Databricks workspace (Azure, AWS, or GCP)
2. **GPU Cluster**: Access to GPU clusters (the job uses `Standard_NC4as_T4_v3` or similar)
3. **Databricks CLI**: Installed and configured
4. **Python 3.8+**: For deployment scripts
5. **Git**: For version control
6. **Data Access**: Tables in Snowflake or Delta Lake with the required data

## Step 1: Configure Your Credentials

### Create `.env` file from template
```bash
cp .env.example .env
```

### Edit `.env` with your Databricks credentials
```bash
# Your workspace URL
DATABRICKS_HOST=https://adb-5678659344564033.13.azuredatabricks.net

# Your Personal Access Token (generate at workspace settings)
DATABRICKS_TOKEN=dapi1234567890abcdefghijklmnopqrst

# Optional: custom root path for bundle
DATABRICKS_ROOT_PATH=/Workspace/Bundles/tightening-anomaly-detection-dev
```

⚠️ **SECURITY WARNING**: Never commit `.env` to version control!

### Generate Databricks Token

1. Go to your Databricks workspace
2. Click profile icon (top right)
3. Select **User Settings**
4. Go to **Developer** tab
5. Click **Generate New Token**
6. Copy the token value (starts with `dapi...`)

## Step 2: Install Databricks CLI

### Install CLI
```bash
# Using pip
pip install databricks-cli

# Or using brew (macOS)
brew install databricks-cli

# Or using chocolatey (Windows)
choco install databricks-cli
```

### Verify installation
```bash
databricks --version
```

## Step 3: Install Databricks CLI Configuration

### Option A: Using `.env` file
```bash
export DATABRICKS_HOST=https://your-workspace.azuredatabricks.net
export DATABRICKS_TOKEN=dapi...
databricks workspace list
```

### Option B: Interactive configuration
```bash
databricks configure --token
# Enter workspace URL: https://your-workspace.azuredatabricks.net
# Enter token: dapi...
```

### Verify configuration
```bash
databricks current-user get
```

## Step 4: Deploy Bundle

### Deploy to Development
```powershell
.\deploy_to_databricks.ps1 -Environment dev
```

### Deploy to Production
```powershell
.\deploy_to_databricks.ps1 -Environment prod
```

### Manual deployment using CLI
```bash
databricks bundle validate
databricks bundle deploy --target dev
```

## Step 5: Verify Deployment

### Check in Databricks UI

1. Navigate to **Workflows** → **Jobs**
2. Look for `tightening-anomaly-detection-job`
3. Click to view job details
4. Check **Runs** tab for any test runs

### Run test job
```bash
databricks jobs run-now --job-id <JOB_ID>
```

## Bundle Structure

```
Tightening/
├── databricks.yml              # Main bundle configuration
├── deploy_to_databricks.ps1    # Deployment script
├── .env.example                # Environment template
├── .env                        # Your credentials (git-ignored)
├── src/
│   ├── notebooks/
│   │   └── TN_AI.py           # Main anomaly detection notebook
│   ├── jobs/
│   │   └── tightening_anomaly_job.yml  # Job definition
│   └── pipelines/             # For future Delta Live Tables
└── resources/
    └── init_scripts/
        └── install_pytorch.sh  # Cluster initialization script
```

## Configuration Details

### databricks.yml

The main configuration file defines:

- **Bundle metadata**: Name, version, environment
- **Workspace connection**: Host, token, root path
- **Target environments**: dev/prod with separate paths
- **Resources**: Notebooks, jobs, pipelines

### Job Configuration (tightening_anomaly_job.yml)

The job runs:
- **Schedule**: Daily at 2 AM UTC (configurable)
- **Cluster**: GPU cluster (Standard_NC4as_T4_v3)
- **Task**: Runs TN_AI notebook with parameters
- **Retries**: Up to 2 retries on failure
- **Timeout**: 1 hour

Modify the cron expression to change schedule:
```yaml
quartz_cron_expression: "0 0 2 * * ?"  # Change this
```

Common schedules:
- `0 0 2 * * ?` - Daily at 2 AM UTC
- `0 0 2 ? * MON-FRI` - Weekdays at 2 AM UTC
- `0 */6 * * * ?` - Every 6 hours
- `0 30 1 * * ?` - Daily at 1:30 AM UTC

## Parameters

### Notebook Parameters

The TN_AI notebook accepts these parameters:

- `similarity_threshold` (default: 0.9): Cosine similarity threshold for anomaly detection
- `curve_length` (default: 128): Length of resampled curves

Override in job definition:
```yaml
base_parameters:
  similarity_threshold: "0.95"
  curve_length: "256"
```

## Cluster Initialization

The bundle includes PyTorch installation script. When cluster starts:

1. `install_pytorch.sh` runs automatically
2. Installs PyTorch with CUDA 11.8 support
3. Cluster is ready for GPU-accelerated computation

To use custom init scripts:
1. Upload to Databricks workspace: `dbfs:/init-scripts/`
2. Reference in job configuration

## Monitoring and Logs

### View job runs
```bash
databricks jobs list-runs --job-id <JOB_ID>
```

### View job logs
```bash
databricks jobs get-output --run-id <RUN_ID>
```

### In Databricks UI
1. Go to **Workflows** → **Jobs**
2. Click job name
3. View **Runs** tab
4. Click run ID to see logs and output

## Updating the Bundle

### After code changes
```bash
# 1. Commit changes to git
git add .
git commit -m "Update notebook or configuration"
git push origin main

# 2. Deploy updated bundle
.\deploy_to_databricks.ps1 -Environment dev

# 3. After testing, deploy to prod
.\deploy_to_databricks.ps1 -Environment prod
```

## Troubleshooting

### "Cannot connect to Databricks"
- Verify `DATABRICKS_HOST` is correct (without /browse or query parameters)
- Verify `DATABRICKS_TOKEN` is not expired (regenerate if needed)
- Check network connectivity

### "Cluster not found"
- Verify cluster type/node exists in your workspace
- Check workspace quotas and limits
- Try different node type in job configuration

### "Notebook not found"
- Verify source notebook path in databricks.yml
- Check workspace permissions (read/write)
- Ensure notebook format is correct

### "PyTorch import error"
- Init script may not have run; check cluster logs
- Verify GPU availability in cluster
- Manually install: `pip install torch --index-url https://download.pytorch.org/whl/cu118`

### "Snowflake tables not accessible"
- Verify table names and database
- Check Databricks workspace has Snowflake connection configured
- Test query in Databricks SQL

## Best Practices

1. **Use Dev/Prod separation**: Deploy to dev first, test, then prod
2. **Version your bundle**: Git tag releases
3. **Monitor job runs**: Set up email alerts for failures
4. **Backup configuration**: Keep `.env.example` updated
5. **Document changes**: Use git commit messages for audit trail
6. **Test after updates**: Always run test job after deployment
7. **Rotate tokens**: Regenerate PAT annually
8. **Review logs**: Monitor notebook output and error messages

## Next Steps

1. ✅ Configure `.env` with your credentials
2. ✅ Install and configure Databricks CLI
3. ✅ Deploy bundle to development
4. ✅ Test job execution
5. ✅ Review anomaly detection results
6. ✅ Configure email notifications
7. ✅ Deploy to production
8. ✅ Monitor ongoing runs

## Support

- [Databricks Bundles Documentation](https://docs.databricks.com/en/dev-tools/bundles/)
- [Databricks CLI Reference](https://docs.databricks.com/en/dev-tools/cli/)
- [Databricks API Documentation](https://docs.databricks.com/api/)
- [PyTorch with CUDA](https://pytorch.org/get-started/locally/)

## Resources

- **Repository**: https://github.com/odzkydw/Tightening
- **Main Script**: TN_AI.py
- **Bundle Config**: databricks.yml
- **Deployment Script**: deploy_to_databricks.ps1

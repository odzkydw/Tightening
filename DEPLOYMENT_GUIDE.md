# Complete Deployment Guide: GitHub ↔ Databricks Sync with Bundle

This guide walks you through syncing your GitHub repository to Databricks with the complete bundle infrastructure.

## Overview

Your project now has three deployment options:

| Method | Use Case | Complexity | Time |
|--------|----------|-----------|------|
| **Bundle Deployment** | Full infrastructure as code | Complete | ~5 min |
| **File-Only Sync** | Quick upload without jobs | Simple | ~2 min |
| **Git Integration** | Auto-sync with GitHub | Medium | ~3 min |

## 🚀 Option 1: Full Bundle Deployment (Recommended)

Deploy the complete Databricks infrastructure including jobs, notebooks, and scheduling.

### Prerequisites
- Databricks workspace
- Databricks CLI installed: `pip install databricks-cli`
- Personal Access Token (PAT)

### Step 1: Configure Environment

```bash
# Copy environment template
cp .env.example .env

# Edit .env with your credentials
# DATABRICKS_HOST=https://adb-5678659344564033.13.azuredatabricks.net
# DATABRICKS_TOKEN=dapi1234567890abcdefghijklmnopqrst
```

### Step 2: Deploy Bundle (PowerShell - Windows)

```powershell
.\deploy_to_databricks.ps1 -Environment dev
```

Expected output:
```
=====================================
Databricks Bundle Deployment
=====================================
Environment: dev

Checking prerequisites...
✓ databricks is installed
✓ git is installed

Verifying Databricks connectivity...
✓ Connected to Databricks workspace
  User: your.email@databricks.com

Deploying bundle to dev...
Validating bundle configuration...
✓ Bundle configuration is valid
Deploying bundle...
✓ Bundle deployed successfully

=====================================
Deployment Complete
=====================================

Bundle: tightening-anomaly-detection
Environment: dev

Next steps:
1. Navigate to your Databricks workspace
2. Go to Workflows -> Jobs
3. Find job: tightening-anomaly-detection-job
4. Test run or configure schedule
```

### Step 3: Deploy Bundle (Python)

```bash
python sync_bundle_to_databricks.py --environment dev --host "https://..." --token "dapi..."
```

### Step 4: Deploy Bundle (Databricks CLI)

```bash
# Set environment variables first
$env:DATABRICKS_HOST = "https://adb-5678659344564033.13.azuredatabricks.net"
$env:DATABRICKS_TOKEN = "dapi1234567890abcdefghijklmnopqrst"

# Validate and deploy
databricks bundle validate
databricks bundle deploy --target dev
```

### Step 5: Verify Deployment in Databricks

1. Navigate to your Databricks workspace
2. Go to **Workflows** → **Jobs**
3. Find `tightening-anomaly-detection-job`
4. Click to view details
5. Click **Run Now** to test
6. Monitor the run in the **Runs** tab

## 🔄 Option 2: Git Integration (Auto-Sync from GitHub)

Enable automatic synchronization of your GitHub repository with Databricks.

### Prerequisites
- GitHub repository connected (already done ✓)
- Databricks workspace with Git integration enabled

### Step 1: Enable Git Repos in Databricks

1. In Databricks workspace, go to **Repos**
2. Click **Clone a Git repository**
3. Enter repository URL: `https://github.com/odzkydw/Tightening.git`
4. Select destination folder: `/Repos/your.email@company.com/Tightening`
5. Click **Clone**

### Step 2: Create Job from Cloned Notebook

1. Navigate to cloned repository
2. Open `src/notebooks/TN_AI.py`
3. Click **Workflows** → **New Job**
4. Configure job settings (name, cluster, schedule)
5. Save and test

### Benefits
- ✅ Auto-pulls latest changes from GitHub
- ✅ Create branches in Databricks
- ✅ No manual uploads needed
- ✅ Full Git history available

## 📤 Option 3: File-Only Sync (Quick Upload)

Upload just the notebooks and scripts without job definitions.

### PowerShell Method

```powershell
.\sync_to_databricks.ps1 `
  -DatabricksHost "https://adb-5678659344564033.13.azuredatabricks.net" `
  -Token "dapi1234567890abcdefghijklmnopqrst" `
  -SourceFile "TN_AI.py" `
  -TargetPath "/Users/your.email@company.com/Tightening/TN_AI"
```

### Python Method

```bash
python sync_to_databricks.py

# Or with environment variables
$env:DATABRICKS_HOST = "https://adb-5678659344564033.13.azuredatabricks.net"
$env:DATABRICKS_TOKEN = "dapi1234567890abcdefghijklmnopqrst"
python sync_to_databricks.py
```

### Manual Upload

1. In Databricks workspace, click **+ Create** → **File**
2. Select `TN_AI.py` from your local machine
3. Upload to workspace
4. Configure cluster and run

## 📋 Bundle Contents

After deployment, your Databricks workspace contains:

```
/Workspace/Bundles/tightening-anomaly-detection/
├── notebooks/
│   └── TN_AI                           # Main anomaly detection notebook
├── jobs/
│   └── tightening_anomaly_job.yml      # Job configuration
├── scripts/
│   ├── TN_AI.py                        # Standalone script
│   └── sync_to_databricks.py           # Sync utility
└── config/
    ├── databricks.yml                  # Bundle configuration
    └── env.example                     # Environment template
```

## ⚙️ Configuration

### Job Schedule

Edit `src/jobs/tightening_anomaly_job.yml` to change:

```yaml
schedule:
  quartz_cron_expression: "0 0 2 * * ?"  # Daily at 2 AM UTC
```

Common cron patterns:
- `0 0 2 * * ?` - Every day at 2:00 AM UTC
- `0 0 2 ? * MON-FRI` - Weekdays at 2:00 AM UTC
- `0 */6 * * * ?` - Every 6 hours
- `0 30 1 * * ?` - Every day at 1:30 AM UTC

### Cluster Settings

Edit job configuration to customize:
- Spark version
- Node type
- Number of workers
- Init scripts

```yaml
new_cluster:
  spark_version: "13.3.x-gpu-ml-scala2.12"
  node_type_id: "Standard_NC4as_T4_v3"
  num_workers: 2
```

### Email Notifications

Configure failure/success alerts:

```yaml
email_notifications:
  on_failure:
    - admin@company.com
    - team@company.com
  on_success:
    - manager@company.com
```

## 🔄 Updating After Changes

### After editing code in GitHub

```bash
# 1. Commit and push changes
git add .
git commit -m "Update: Increase similarity threshold"
git push origin main

# 2. Redeploy to dev
.\deploy_to_databricks.ps1 -Environment dev

# 3. Test in Databricks workspace
# Go to Jobs → Run Now

# 4. After verification, deploy to prod
.\deploy_to_databricks.ps1 -Environment prod
```

### After editing .env or configuration

```bash
# Update environment variables
# Edit .env

# Redeploy bundle
.\deploy_to_databricks.ps1 -Environment dev
```

## 🧪 Testing

### Test Job Execution

1. Go to **Workflows** → **Jobs** → `tightening-anomaly-detection-job`
2. Click **Run Now**
3. Monitor execution in **Runs** tab
4. View logs and output

### Check Results

```bash
# List recent runs
databricks jobs list-runs --job-id <JOB_ID>

# Get run output
databricks jobs get-output --run-id <RUN_ID>
```

### In Databricks SQL

Query the results table:

```sql
SELECT * FROM tightening_anomalies
WHERE claims_similarity > 0.95
ORDER BY claims_similarity DESC
LIMIT 20
```

## 🔒 Security Checklist

- [ ] `.env` file is git-ignored ✓
- [ ] Credentials never committed to GitHub ✓
- [ ] Databricks token is not expired
- [ ] Only share workspace URL, never token
- [ ] Rotate tokens annually
- [ ] Review job access and execution logs

## 📊 Monitoring

### Check Job Status

```bash
# View job details
databricks jobs get --job-id <JOB_ID>

# List last 10 runs
databricks jobs list-runs --job-id <JOB_ID> --max-results 10

# Get specific run output
databricks jobs get-output --run-id <RUN_ID>
```

### Databricks UI Monitoring

1. **Workflows** → **Jobs** → Select job
2. **Runs** tab shows execution history
3. Click run ID to view:
   - Output and logs
   - Execution time
   - Cluster details
   - Error messages (if any)

### Email Alerts

Configure in `databricks.yml`:
- Get notified of job failures
- Get notified of successful runs (optional)

## 🛠️ Troubleshooting

| Issue | Solution |
|-------|----------|
| "Cannot connect" | Verify DATABRICKS_HOST and DATABRICKS_TOKEN in .env |
| "Cluster not found" | Check node type availability in workspace quotas |
| "PyTorch import error" | Verify init script ran; check cluster logs |
| "Notebook not found" | Verify notebook path in databricks.yml |
| "Deployment timeout" | Try again or check network connectivity |

## 📚 Documentation

- [README.md](README.md) - Project overview and features
- [BUNDLE_SETUP.md](BUNDLE_SETUP.md) - Detailed bundle setup guide
- [DATABRICKS_SYNC.md](DATABRICKS_SYNC.md) - Sync methods reference
- [QUICK_START.md](QUICK_START.md) - Quick reference card

## 🎯 Next Steps

1. ✅ Configure `.env` with Databricks credentials
2. ✅ Choose deployment method (Bundle recommended)
3. ✅ Deploy to development environment
4. ✅ Test job execution
5. ✅ Review anomaly results
6. ✅ Configure email notifications
7. ✅ Deploy to production
8. ✅ Monitor ongoing runs

## ❓ FAQ

**Q: What if I need to change the similarity threshold?**
A: Edit the base_parameters in `src/jobs/tightening_anomaly_job.yml` or pass it at runtime.

**Q: Can I run the job multiple times?**
A: Yes, set `max_concurrent_runs: 2` or higher in job configuration.

**Q: How do I delete the bundle?**
A: Use `databricks workspace delete /Workspace/Bundles/tightening-anomaly-detection` or delete via UI.

**Q: Can I use a different cluster?**
A: Yes, modify `new_cluster` configuration in the job definition.

**Q: How often should I rotate my token?**
A: Regenerate PAT annually or if compromised; mark old token as revoked.

## 📞 Support

For issues or questions:
1. Check [Databricks Documentation](https://docs.databricks.com)
2. Review bundle configuration in `databricks.yml`
3. Check job logs in Databricks UI
4. Verify environment configuration in `.env`

---

**Repository**: https://github.com/odzkydw/Tightening  
**Last Updated**: 2026-12-14  
**Bundle Version**: 0.1.0

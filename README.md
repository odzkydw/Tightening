# Tightening Anomaly Detection on Databricks

A complete Databricks bundle for detecting anomalies in tightening (ZG) curve data using machine learning and cosine-similarity scoring.

## Overview

This project analyzes tightening curve measurements (angle/torque data) to detect anomalies by:
1. Loading reference measurements known to be defective (from CLAIMS table)
2. Normalizing and resampling curves to fixed length
3. Computing cosine-similarity scores against unreviewed candidates
4. Identifying measurements that closely resemble known defects

**Key Features:**
- ✅ Databricks bundle with job scheduling
- ✅ GPU-accelerated PyTorch processing
- ✅ Delta Lake integration for results persistence
- ✅ Automated daily execution
- ✅ Email notifications on failure
- ✅ Dev/Prod environment separation

## Quick Start

### 1. Prerequisites

- Databricks workspace (Azure, AWS, or GCP)
- Databricks Personal Access Token
- Databricks CLI installed (`pip install databricks-cli`)
- Python 3.8+ and Git
- Access to Snowflake tables (or Delta Lake with equivalent data)

### 2. Clone Repository

```bash
git clone https://github.com/odzkydw/Tightening.git
cd Tightening
```

### 3. Configure Credentials

```bash
# Copy environment template
cp .env.example .env

# Edit with your credentials
# DATABRICKS_HOST=https://your-workspace.azuredatabricks.net
# DATABRICKS_TOKEN=dapi...
```

### 4. Deploy to Databricks

**Option A: PowerShell (Windows)**
```powershell
.\deploy_to_databricks.ps1 -Environment dev
```

**Option B: Python**
```bash
python sync_bundle_to_databricks.py --environment dev
```

**Option C: Manual CLI**
```bash
databricks bundle validate
databricks bundle deploy --target dev
```

### 5. Test Execution

In your Databricks workspace:
1. Go to **Workflows** → **Jobs**
2. Find `tightening-anomaly-detection-job`
3. Click **Run Now** to test
4. View job output and logs

### 6. Deploy to Production

After successful testing:
```powershell
.\deploy_to_databricks.ps1 -Environment prod
```

## Project Structure

```
Tightening/
├── README.md                           # This file
├── QUICK_START.md                      # Quick reference
├── BUNDLE_SETUP.md                     # Detailed bundle guide
├── DATABRICKS_SYNC.md                  # Sync methods guide
│
├── databricks.yml                      # Main bundle configuration
├── deploy_to_databricks.ps1            # PowerShell deployment script
├── sync_bundle_to_databricks.py        # Python sync script (complete bundle)
├── sync_to_databricks.ps1              # PowerShell file sync only
├── sync_to_databricks.py               # Python file sync only
│
├── .env.example                        # Environment configuration template
├── .gitignore                          # Git ignore rules
│
├── TN_AI.py                            # Standalone anomaly detection script
│
├── src/
│   ├── notebooks/
│   │   └── TN_AI.py                   # Databricks notebook (enhanced)
│   ├── jobs/
│   │   └── tightening_anomaly_job.yml  # Job definition and schedule
│   └── pipelines/                      # Reserved for Delta Live Tables
│
└── resources/
    └── init_scripts/
        └── install_pytorch.sh           # GPU cluster setup script
```

## Usage Patterns

### Full Bundle Deployment (Recommended)

Deploy everything at once including jobs, notebooks, and configuration:

```bash
# Option 1: PowerShell
.\deploy_to_databricks.ps1 -Environment dev

# Option 2: Python
python sync_bundle_to_databricks.py --environment dev

# Option 3: Databricks CLI
databricks bundle deploy --target dev
```

**Benefits:**
- Single command deployment
- Reproducible infrastructure
- Dev/Prod environment separation
- Job scheduling and monitoring
- Full audit trail via Git

### File-Only Sync

Upload just the notebooks and scripts without job definitions:

```bash
# PowerShell
.\sync_to_databricks.ps1 `
  -DatabricksHost "https://your-workspace.azuredatabricks.net" `
  -Token "dapi..." `
  -TargetPath "/Users/you@company.com/Tightening/TN_AI"

# Python
python sync_to_databricks.py
```

### Manual Upload

Upload to Databricks workspace directly:
1. Navigate to Workspace
2. Click **+ Create** → **File**
3. Upload TN_AI.py or notebooks
4. Run as notebook

## Configuration

### Environment Variables (.env)

```bash
# Databricks connection
DATABRICKS_HOST=https://adb-5678659344564033.13.azuredatabricks.net
DATABRICKS_TOKEN=dapi1234567890abcdefghijklmnopqrst
DATABRICKS_ROOT_PATH=/Workspace/Bundles/tightening-anomaly-detection

# Source data tables
VIEW_TABLE=snowflake_DB_TL_MFG_S.TL_MFG.ENT_TIGHTENING_ZG_VIEW
NOK_TABLE=snowflake_DB_TL_MFG_S.TL_MFG.ENT_TIGHTENING_ZG_NOK
CLAIMS_TABLE=snowflake_DB_TL_MFG_S.TL_MFG.ENT_TIGHTENING_ZG_CLAIMS

# Detection parameters
CURVE_LENGTH=128              # Resampled curve length
SIMILARITY_THRESHOLD=0.9      # Cosine similarity threshold

# Cluster settings
CLUSTER_SPARK_VERSION=13.3.x-gpu-ml-scala2.12
CLUSTER_NODE_TYPE=Standard_NC4as_T4_v3
CLUSTER_NUM_WORKERS=2

# Job scheduling
JOB_SCHEDULE_CRON=0 0 2 * * ?  # Daily at 2 AM UTC
JOB_EMAIL_ON_FAILURE=admin@company.com
```

### databricks.yml

Main bundle configuration with:
- Bundle metadata and versioning
- Workspace connection settings
- Target environments (dev/prod)
- Resource definitions (notebooks, jobs, pipelines)

Edit to customize:
- Job schedule (cron expression)
- Cluster configuration
- Email notifications
- Notebook parameters
- Deployment paths

### Job Configuration

Schedule the job to run on a regular cadence:

```yaml
schedule:
  quartz_cron_expression: "0 0 2 * * ?"  # Daily at 2 AM UTC
  pause_status: "UNPAUSED"
```

Common cron patterns:
- `0 0 2 * * ?` - Every day at 2:00 AM UTC
- `0 0 2 ? * MON-FRI` - Every weekday at 2:00 AM
- `0 */6 * * * ?` - Every 6 hours
- `0 30 1 * * ?` - Every day at 1:30 AM UTC

## Data Model

### Input Tables (Snowflake)

**ENT_TIGHTENING_ZG_VIEW** - All measurements
- UNITID, PROGRAMID, UNITPROGRAMORIGINALPLANTID
- RESULTID, RESULTDATETIME
- FINALANGLE, FINALTORQUE (double)
- GRAPHANGLEHEX, GRAPHTORQUEHEX (hex-encoded curves)

**ENT_TIGHTENING_ZG_NOK** - Known bad (caught by filter)
- UNITPROGRAMORIGINALPLANTID (key for joining)

**ENT_TIGHTENING_ZG_CLAIMS** - Known bad (caught later)
- Same structure as VIEW

### Output Table (Delta Lake)

**tightening_anomalies** - Detected anomalies
- UNITID, PROGRAMID, UNITPROGRAMORIGINALPLANTID
- RESULTID, RESULTDATETIME
- UNITNAME, PROGRAMNAME
- FINALANGLE, FINALTORQUE
- **claims_similarity** (0.0-1.0 score)
- **nearest_claims_resultid** (reference measurement)

## Algorithm

### 1. Curve Decoding
Hex string → little-endian float32 samples
Handles NaN/Inf patterns from sensor errors

### 2. Resampling
Variable-length curves → 128-point standardized curves
Uses linear interpolation

### 3. Normalization
Per-channel z-score normalization (mean=0, std=1)
Computed on reference (CLAIMS) data

### 4. Cosine Similarity
L2-normalized vectors → similarity matrix
Finds nearest-neighbor in claim dataset

### 5. Anomaly Detection
Similarity > threshold (0.9) → anomaly detected
Saves results to tightening_anomalies table

## Performance

- **Input**: 1,000,000+ measurements
- **Processing**: ~2-5 minutes (depending on cluster size)
- **GPU**: NVIDIA T4 (12GB VRAM)
- **Output**: Anomaly scores and reference IDs

## Monitoring

### View Job Runs

```bash
databricks jobs list-runs --job-id <JOB_ID>
```

### View Job Output

```bash
databricks jobs get-output --run-id <RUN_ID>
```

### In Databricks UI

1. Go to **Workflows** → **Jobs**
2. Click job name
3. View **Runs** tab
4. Click run ID for logs

### Email Alerts

Configure in `databricks.yml`:
```yaml
email_notifications:
  on_failure:
    - admin@company.com
    - team@company.com
  on_success:
    - manager@company.com
```

## Troubleshooting

### "Cannot connect to Databricks"
- ✅ Verify DATABRICKS_HOST (without /browse or ?o=...)
- ✅ Verify DATABRICKS_TOKEN is not expired
- ✅ Regenerate token if needed

### "PyTorch import error"
- ✅ Check cluster init script ran successfully
- ✅ View cluster logs for errors
- ✅ Manually install: `pip install torch --index-url https://download.pytorch.org/whl/cu118`

### "Snowflake tables not accessible"
- ✅ Verify table names match your environment
- ✅ Check Databricks Snowflake connection
- ✅ Test query in Databricks SQL

### "Cluster quota exceeded"
- ✅ Check workspace quotas
- ✅ Verify node type availability
- ✅ Try different node type in job config

## Development

### Local Testing

Run the standalone script locally (requires Databricks connection):

```bash
# Set credentials
export DATABRICKS_HOST=https://...
export DATABRICKS_TOKEN=dapi...

# Run script
python TN_AI.py
```

### Modifying Notebooks

1. Edit `src/notebooks/TN_AI.py`
2. Commit and push to GitHub
3. Redeploy: `.\deploy_to_databricks.ps1 -Environment dev`
4. Test in Databricks workspace
5. After verification, deploy to prod

### Version Control

Track changes with Git:

```bash
git add .
git commit -m "Update: Increase similarity threshold to 0.95"
git push origin main
```

## Best Practices

1. **Use Dev/Prod separation**: Always test in dev first
2. **Environment variables**: Keep credentials in .env (git-ignored)
3. **Job monitoring**: Check logs and email alerts regularly
4. **Regular backups**: Git commit all changes
5. **Token rotation**: Regenerate PAT annually
6. **Documentation**: Update databricks.yml comments
7. **Testing**: Run test jobs after any changes
8. **Scaling**: Monitor job duration; adjust cluster size if needed

## Security

⚠️ **Never commit credentials to version control:**

- `.env` file is git-ignored ✅
- Use environment variables for secrets ✅
- Rotate tokens regularly ✅
- Use workspace-level secrets for production ✅
- Audit job access and execution ✅

## Support & Documentation

- [Databricks Documentation](https://docs.databricks.com)
- [Databricks Bundles](https://docs.databricks.com/en/dev-tools/bundles/)
- [Databricks CLI](https://docs.databricks.com/en/dev-tools/cli/)
- [PyTorch Documentation](https://pytorch.org/docs/)
- [Snowflake Integration](https://docs.databricks.com/en/compute/snowflake-connector.html)

## Contributing

Contributions welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Test changes locally
4. Submit a pull request

## License

[Add your license here]

## Authors

- Original anomaly detection algorithm: [Author]
- Databricks bundle: Copilot
- Contact: [Your email]

---

**Repository**: https://github.com/odzkydw/Tightening  
**Last Updated**: 2026-12-14

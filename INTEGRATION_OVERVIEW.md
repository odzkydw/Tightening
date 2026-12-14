# Integration Overview: GitHub ↔ Databricks Bundle

## System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    GITHUB REPOSITORY                            │
│         github.com/odzkydw/Tightening                           │
│                                                                  │
│  ├─ TN_AI.py              (Standalone script)                   │
│  ├─ src/notebooks/        (Databricks notebooks)                │
│  ├─ src/jobs/             (Job definitions)                     │
│  ├─ resources/            (Init scripts, configs)               │
│  ├─ databricks.yml        (Bundle configuration)                │
│  ├─ *.md                  (Documentation)                       │
│  └─ deploy_*.ps1/*.py     (Deployment tools)                    │
│                                                                  │
└──────────────────┬──────────────────────────────────────────────┘
                   │
                   │ git clone / git push
                   ↓
┌─────────────────────────────────────────────────────────────────┐
│              LOCAL DEVELOPMENT ENVIRONMENT                      │
│         C:\Users\odzkydw\Tightening                             │
│                                                                  │
│  ├─ Configure .env (credentials)                               │
│  ├─ Run deployment script                                       │
│  │  ├─ PowerShell: deploy_to_databricks.ps1                    │
│  │  ├─ Python:     sync_bundle_to_databricks.py                │
│  │  └─ CLI:        databricks bundle deploy                    │
│  └─ Git commit & push                                           │
│                                                                  │
└──────────────────┬──────────────────────────────────────────────┘
                   │
                   │ REST API / Databricks CLI
                   │ (authenticated with PAT)
                   ↓
┌─────────────────────────────────────────────────────────────────┐
│          DATABRICKS WORKSPACE (Dev/Prod)                        │
│                                                                  │
│  Notebooks:                                                      │
│  ├─ /Workspace/Bundles/tightening-anomaly-detection/           │
│  │  └─ notebooks/TN_AI.py                                      │
│  │                                                              │
│  Jobs & Scheduling:                                             │
│  ├─ Workflow: tightening-anomaly-detection-job                 │
│  │  ├─ Schedule: Daily @ 2 AM UTC (configurable cron)          │
│  │  ├─ Cluster: GPU (Standard_NC4as_T4_v3)                     │
│  │  └─ Task: Run TN_AI notebook with parameters                │
│  │                                                              │
│  Results (Delta Lake):                                          │
│  └─ Table: tightening_anomalies                                │
│     └─ Columns: unit_id, program_id, similarity_score, ...     │
│                                                                  │
└──────────────────┬──────────────────────────────────────────────┘
                   │
                   │ SQL queries / BI tools
                   ↓
┌─────────────────────────────────────────────────────────────────┐
│              ANALYSIS & MONITORING                              │
│                                                                  │
│  ├─ Databricks SQL queries                                      │
│  ├─ Email notifications (on failure)                           │
│  ├─ Dashboard visualizations                                    │
│  └─ Anomaly reports                                             │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

## Component Relationships

### 1. Configuration Management

```
.env (local, git-ignored)
  ├─ DATABRICKS_HOST
  ├─ DATABRICKS_TOKEN
  └─ DATABRICKS_ROOT_PATH
         │
         ↓
databricks.yml (version-controlled)
  ├─ workspace.host = env.DATABRICKS_HOST
  ├─ workspace.token = env.DATABRICKS_TOKEN
  └─ workspace.root_path = env.DATABRICKS_ROOT_PATH
```

### 2. Deployment Pipeline

```
Local Repository
  ├─ Edit code (TN_AI.py, notebooks)
  ├─ Update config (databricks.yml)
  ├─ Commit to Git
  └─ Push to GitHub
         │
         ↓
Deployment Script (Choose One)
  ├─ deploy_to_databricks.ps1 (PowerShell)
  ├─ sync_bundle_to_databricks.py (Python)
  └─ databricks bundle deploy (CLI)
         │
         ↓
Databricks Workspace
  ├─ Validate bundle
  ├─ Upload resources (notebooks, jobs)
  ├─ Create/update job
  └─ Configure schedule
```

### 3. Execution Flow

```
Scheduled Time (Cron Expression)
         │
         ↓
Databricks Job Trigger
         │
         ├─ Provision GPU cluster
         ├─ Run init script (install PyTorch)
         └─ Execute notebook (TN_AI.py)
              │
              ├─ Load reference data (CLAIMS)
              ├─ Normalize curves
              ├─ Score candidates vs references
              └─ Save anomalies to Delta table
                   │
                   ├─ Email notification (if configured)
                   └─ Log results
```

## File Synchronization Matrix

| Source File | → | Destination | Purpose |
|-------------|---|-------------|---------|
| TN_AI.py | → | /Workspace/Bundles/.../scripts/ | Standalone reference |
| src/notebooks/TN_AI.py | → | /Workspace/Bundles/.../notebooks/TN_AI | Main execution notebook |
| src/jobs/tightening_anomaly_job.yml | → | Bundle metadata | Job definition |
| .env | (stays local) | N/A | Credentials (git-ignored) |
| databricks.yml | → | Bundle config | Deployment configuration |
| resources/init_scripts/ | → | DBFS or cluster init | GPU setup |

## Deployment Methods Comparison

| Aspect | Bundle Deploy | File Sync | Git Integration |
|--------|--------------|-----------|-----------------|
| **Infrastructure** | ✅ Jobs, schedules | ❌ Files only | ✅ Notebooks, repos |
| **Automation** | ✅ Scheduled execution | ❌ Manual | ✅ Auto-sync |
| **Complexity** | 🟡 Medium | 🟢 Simple | 🟡 Medium |
| **Dev/Prod** | ✅ Full separation | ❌ Manual | 🟡 Branch-based |
| **Git History** | ✅ Full tracking | ✅ Full tracking | ✅ Native integration |
| **Recommended** | ✅✅✅ | 🟢 For quick tests | 🟡 For teams |

## Credential Flow

```
┌─────────────────────────────────────────┐
│ User provides credentials (locally)     │
│ - DATABRICKS_HOST                       │
│ - DATABRICKS_TOKEN                      │
└──────────────┬──────────────────────────┘
               │
      ┌────────┴────────┐
      │                 │
      ↓                 ↓
   .env file     Environment vars
   (local)       (temporary)
      │                 │
      └────────┬────────┘
               │
        ┌──────┴─────────────────────┐
        │                            │
        ↓                            ↓
  Deployment Script        Databricks CLI
        │                            │
        └──────────┬─────────────────┘
                   │
            ┌──────┴──────────┐
            │                 │
            ↓                 ↓
    REST API Calls    Bundle Deployment
            │                 │
            └──────────┬───────┘
                       │
                       ↓
            Databricks Workspace
            (Authenticated session)
```

**Security Notes:**
- ✅ Credentials stay local (.env is git-ignored)
- ✅ Token passed only over HTTPS
- ✅ No hardcoded secrets in code
- ✅ Tokens can be rotated anytime

## Data Flow

```
Snowflake Tables (Data Source)
├─ ENT_TIGHTENING_ZG_VIEW (all measurements)
├─ ENT_TIGHTENING_ZG_CLAIMS (known defects)
└─ ENT_TIGHTENING_ZG_NOK (filtered defects)
        │
        │ SQL query in notebook
        ↓
Pandas DataFrames (Python processing)
├─ Load & decode hex curves
├─ Resample to fixed length
├─ Normalize (z-score)
└─ Compute L2 norm
        │
        │ NumPy array
        ↓
PyTorch Tensors (GPU acceleration)
├─ Transfer to GPU
├─ Compute similarity matrix
└─ Find max similarity per candidate
        │
        │ NumPy result
        ↓
Results DataFrame
├─ Anomalies > threshold
└─ Sort by similarity score
        │
        │ Spark DataFrame
        ↓
Delta Lake Table (tightening_anomalies)
└─ Persistent storage
        │
        │ SQL queries
        ↓
Analysis & Reporting
```

## Monitoring & Observability

### Job Execution Tracking
```
Job Run
├─ Start time
├─ Cluster initialization
├─ Notebook execution
│  ├─ Load data: 30s
│  ├─ Normalize: 20s
│  └─ Compute similarity: 2m
├─ Results saving
├─ End time
└─ Status (SUCCESS/FAILED)
     │
     ├─ Email notification (if configured)
     └─ Logs & output retention
```

### Results Inspection
```
Query: SELECT * FROM tightening_anomalies

Results:
├─ UNITID (source identifier)
├─ PROGRAMID (program version)
├─ claims_similarity (0.0-1.0 score)
├─ nearest_claims_resultid (reference match)
└─ ... metadata

Dashboard:
├─ Time series of anomalies found
├─ Distribution by unit/program
├─ Similarity score histogram
└─ Trend analysis
```

## Versioning & Change Management

```
Git Branch Strategy
├─ main (production ready)
│  └─ Tagged releases (v0.1.0, etc.)
├─ develop (testing)
└─ feature/* (work in progress)
     │
     ├─ Merge → develop
     ├─ Deploy to databricks (dev target)
     ├─ Test
     ├─ Merge → main
     └─ Deploy to databricks (prod target)
```

## Environment Separation

```
Development Environment
├─ Target: /Workspace/Bundles/tightening-anomaly-detection-dev
├─ Cluster: Standard_NC4as_T4_v3 (single node or small cluster)
├─ Testing: Run job manually or on-demand
└─ Results: Stored in dev tables

Production Environment
├─ Target: /Workspace/Bundles/tightening-anomaly-detection-prod
├─ Cluster: Standard_NC4as_T4_v3 (larger or reserved)
├─ Scheduling: Automatic daily execution
└─ Results: Stored in prod tables with backups
```

## Integration Checklist

- [ ] GitHub repository created (`odzkydw/Tightening`)
- [ ] Git initialized locally with commits
- [ ] Databricks workspace access confirmed
- [ ] Personal Access Token generated
- [ ] `.env` configured with credentials
- [ ] `.env` added to `.gitignore` (secrets protected)
- [ ] Deploy script tested (dev environment)
- [ ] Bundle deployed successfully
- [ ] Job visible in Databricks workspace
- [ ] Test run executed successfully
- [ ] Results visible in Delta table
- [ ] Email notifications working (optional)
- [ ] Production deployment planned
- [ ] Monitoring/alerting configured
- [ ] Team members briefed on deployment process

## Troubleshooting Integration Issues

| Problem | Cause | Solution |
|---------|-------|----------|
| Token rejected | Expired or wrong token | Regenerate PAT in workspace settings |
| Cluster not found | Wrong node type | Check availability in workspace quotas |
| Import error (PyTorch) | Init script didn't run | Check cluster logs, manually install if needed |
| Notebook not found | Wrong path in bundle config | Verify path matches deployment target |
| Results not appearing | Query tables wrong | Check table names in notebook vs configuration |
| Job not triggering | Schedule disabled or wrong cron | Verify schedule in job settings |

## Next Steps

1. **Local Setup**: Configure `.env` with your Databricks credentials
2. **Initial Deploy**: Run deployment script to dev environment
3. **Verification**: Test job execution in Databricks workspace
4. **Production Deploy**: Promote to prod after successful testing
5. **Monitoring**: Set up alerts and monitor ongoing runs
6. **Optimization**: Adjust cluster settings based on performance

---

**This integration enables:**
- ✅ Infrastructure as Code (IaC) with Databricks Bundles
- ✅ Version control of all configurations and code
- ✅ Automated, scheduled job execution
- ✅ Dev/Prod separation and testing workflows
- ✅ Full audit trail via Git history
- ✅ Reproducible deployments
- ✅ Team collaboration and knowledge sharing

**Repository**: https://github.com/odzkydw/Tightening  
**Last Updated**: 2026-12-14  
**Status**: ✅ Ready for Deployment

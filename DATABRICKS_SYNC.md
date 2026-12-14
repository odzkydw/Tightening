# Syncing TN_AI.py to Databricks

This guide explains how to sync your TN_AI.py file from GitHub to Databricks.

## Prerequisites

- Databricks workspace access
- Personal Access Token (PAT) from Databricks
- Python 3.x OR PowerShell (depending on method chosen)

## Getting Your Databricks Credentials

### 1. Find Your Workspace URL
- Navigate to your Databricks workspace in a browser
- Copy the base URL from the address bar
- Example: `https://adb-5678659344564033.13.azuredatabricks.net`
- ⚠️ **Do NOT include** query parameters like `?o=...` or `/browse/...`

### 2. Create a Personal Access Token (PAT)
1. In your Databricks workspace, click your profile icon (top right)
2. Select **User Settings**
3. Go to **Developer** tab
4. Click **Generate New Token**
5. Give it a name (e.g., "GitHub Sync")
6. Set expiration (optional, but recommended for security)
7. Click **Generate**
8. **Copy the full token** immediately (it won't be shown again)
   - It typically starts with `dapi...`

### 3. Find Your Target Path
Options:
- **User directory:** `/Users/your.email@example.com/Tightening/TN_AI`
- **Shared workspace:** `/Workspace/Shared/Tightening/TN_AI`
- **Repos directory:** `/Repos/your.email@example.com/Tightening/TN_AI` (if using Git integration)

---

## Method 1: Using PowerShell (Recommended for Windows)

### Quick Start
```powershell
.\sync_to_databricks.ps1 `
  -DatabricksHost "https://adb-5678659344564033.13.azuredatabricks.net" `
  -Token "dapi1234567890abcdefghijklmnopqrst" `
  -SourceFile "TN_AI.py" `
  -TargetPath "/Users/me@example.com/Tightening/TN_AI"
```

### Using Environment Variables
```powershell
$env:DATABRICKS_HOST = "https://adb-5678659344564033.13.azuredatabricks.net"
$env:DATABRICKS_TOKEN = "dapi1234567890abcdefghijklmnopqrst"

# Then run the Python script
python sync_to_databricks.py
```

### Expected Output
```
========================================
Databricks File Sync (PowerShell)
========================================
📤 Uploading TN_AI.py to /Users/me@example.com/Tightening/TN_AI...
   Host: https://adb-5678659344564033.13.azuredatabricks.net
   Target: /Users/me@example.com/Tightening/TN_AI
✅ Successfully uploaded to Databricks!
   Path: /Users/me@example.com/Tightening/TN_AI
```

---

## Method 2: Using Python Script

### Quick Start
```bash
python sync_to_databricks.py
```

You'll be prompted for:
- Databricks Workspace URL
- Databricks Personal Access Token
- Target path (optional, has a default)

### With Arguments
```bash
set DATABRICKS_HOST=https://adb-5678659344564033.13.azuredatabricks.net
set DATABRICKS_TOKEN=dapi1234567890abcdefghijklmnopqrst
set LOCAL_FILE=TN_AI.py
set DATABRICKS_PATH=/Users/me@example.com/Tightening/TN_AI

python sync_to_databricks.py
```

---

## Method 3: Using Databricks Git Integration (Recommended for Automation)

If your Databricks workspace has Git integration enabled:

1. Go to Databricks workspace → **Repos**
2. Click **Clone a Git repository**
3. Enter: `https://github.com/odzkydw/Tightening.git`
4. Choose a folder path (e.g., `/Repos/me@example.com/Tightening`)
5. Click **Clone**

The TN_AI.py file will now be available at:
```
/Repos/me@example.com/Tightening/TN_AI.py
```

**Benefits:**
- Auto-pulls latest changes from GitHub
- Create branches directly in Databricks
- Pull/push changes without scripts

---

## Method 4: Using Databricks CLI

### Install Databricks CLI
```bash
pip install databricks-cli
```

### Configure Authentication
```bash
databricks configure --token
# Enter: https://adb-5678659344564033.13.azuredatabricks.net
# Enter your PAT
```

### Upload File
```bash
databricks workspace import --format SOURCE --language PYTHON \
  TN_AI.py /Users/me@example.com/Tightening/TN_AI
```

---

## Running TN_AI.py in Databricks

### Option A: Create a Databricks Job
1. Go to **Workflows** → **Jobs**
2. Click **Create Job**
3. Set to run your notebook/script
4. Configure cluster (e.g., GPU cluster)
5. Set schedule if needed

### Option B: Run as a Notebook
1. Navigate to your uploaded file in Databricks
2. Click **Run**
3. Select or create a cluster (needs GPU for torch acceleration)

### Option C: Import as a Notebook
1. Open the uploaded file in Databricks
2. Click **Edit** → **Convert to Notebook**
3. Run cells individually

---

## Troubleshooting

### "Authentication Failed"
- ✅ Verify token is not expired
- ✅ Verify token has correct permissions
- ✅ Regenerate a new token if needed

### "Invalid Path"
- ✅ Verify the target path exists or is in a valid directory
- ✅ Use `/Users/your.email@example.com/...` format for personal folders

### "File Not Found"
- ✅ Ensure TN_AI.py is in the same directory as the sync script
- ✅ Use absolute paths or check working directory

### "Timeout"
- ✅ Check internet connection
- ✅ Verify Databricks host URL is reachable
- ✅ Large files might need longer timeout (edit script if needed)

---

## Security Best Practices

⚠️ **NEVER** commit your Databricks token to version control!

Instead:
- Use environment variables: `$env:DATABRICKS_TOKEN`
- Use `.gitignore` to exclude files with secrets
- Rotate tokens regularly
- Use short-lived tokens when possible
- Delete unused tokens

---

## Next Steps

After uploading to Databricks:
1. Verify the file is accessible in Databricks workspace
2. Create a Databricks cluster with GPU support (if needed for PyTorch)
3. Create a job to run the script on a schedule
4. Monitor execution and results

---

## Questions?

Refer to:
- [Databricks API Documentation](https://docs.databricks.com/api/workspace/workspaceobjectjobsapi)
- [Databricks CLI Guide](https://docs.databricks.com/en/dev-tools/cli/)
- [Databricks Git Integration](https://docs.databricks.com/en/repos/)

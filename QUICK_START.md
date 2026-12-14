# Quick Start: Sync to Databricks

## 🚀 Fastest Way (Windows PowerShell)

```powershell
# 1. Set your credentials
$host = "https://adb-5678659344564033.13.azuredatabricks.net"  # Your workspace URL
$token = "dapi..."  # Your Databricks PAT
$path = "/Users/me@example.com/Tightening/TN_AI"  # Your target path

# 2. Run sync
.\sync_to_databricks.ps1 -DatabricksHost $host -Token $token -TargetPath $path
```

## 📋 What You Need

1. **Databricks Workspace URL** (from browser address bar)
   - Example: `https://adb-5678659344564033.13.azuredatabricks.net`

2. **Databricks Personal Access Token (PAT)**
   - Generate at: Workspace → User Settings → Developer → Generate New Token
   - Example: `dapi1234567890abcdefghijklmnopqrst`

3. **Target Path in Databricks** (choose one)
   - Personal: `/Users/your.email@example.com/Tightening/TN_AI`
   - Shared: `/Workspace/Shared/Tightening/TN_AI`

## ✅ Alternative Methods

### Python Script
```bash
python sync_to_databricks.py
# Then follow prompts
```

### Git Integration (Best for Automation)
In Databricks:
1. Repos → Clone a Git repository
2. Enter: `https://github.com/odzkydw/Tightening.git`
3. Select folder and clone

### Databricks CLI
```bash
pip install databricks-cli
databricks configure --token
databricks workspace import --format SOURCE --language PYTHON TN_AI.py /Users/me@example.com/Tightening/TN_AI
```

## 🔒 Security Reminders
- ⚠️ Never commit your token to GitHub
- Use environment variables: `$env:DATABRICKS_TOKEN`
- Rotate tokens regularly

## 📚 Full Documentation
See `DATABRICKS_SYNC.md` for detailed instructions, troubleshooting, and all 4 methods.

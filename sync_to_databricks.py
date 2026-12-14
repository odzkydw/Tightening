#!/usr/bin/env python3
"""
Sync TN_AI.py from GitHub to Databricks Workspace
Run this script with your Databricks credentials to upload the file.
"""

import os
import sys
import requests
from pathlib import Path

def sync_to_databricks(
    databricks_host: str,
    databricks_token: str,
    local_file: str,
    databricks_path: str,
) -> bool:
    """
    Upload a Python file to Databricks workspace.
    
    Args:
        databricks_host: Databricks workspace URL (e.g., https://adb-xxx.azuredatabricks.net)
        databricks_token: Databricks Personal Access Token (PAT)
        local_file: Local file path to upload
        databricks_path: Target path in Databricks (e.g., /Users/user@example.com/TN_AI)
    
    Returns:
        True if successful, False otherwise
    """
    # Validate inputs
    if not os.path.exists(local_file):
        print(f"❌ Error: Local file not found: {local_file}")
        return False
    
    if not databricks_host.startswith("https://"):
        databricks_host = f"https://{databricks_host}"
    
    # Read file content
    with open(local_file, 'r', encoding='utf-8') as f:
        file_content = f.read()
    
    # Prepare API request
    url = f"{databricks_host.rstrip('/')}/api/2.0/workspace/import"
    
    headers = {
        "Authorization": f"Bearer {databricks_token}",
        "Content-Type": "application/json"
    }
    
    # Convert content to base64 for the API
    import base64
    encoded_content = base64.b64encode(file_content.encode('utf-8')).decode('utf-8')
    
    payload = {
        "path": databricks_path,
        "format": "SOURCE",
        "language": "PYTHON",
        "overwrite": True,
        "content": encoded_content
    }
    
    # Upload file
    print(f"📤 Uploading {local_file} to {databricks_path}...")
    try:
        response = requests.post(url, json=payload, headers=headers, timeout=30)
        
        if response.status_code == 200:
            print(f"✅ Successfully uploaded to Databricks!")
            print(f"   Path: {databricks_path}")
            return True
        else:
            print(f"❌ Upload failed with status {response.status_code}")
            print(f"   Response: {response.text}")
            return False
            
    except requests.exceptions.RequestException as e:
        print(f"❌ Error connecting to Databricks: {e}")
        return False


def main():
    """Main entry point"""
    print("=" * 60)
    print("Databricks File Sync Tool")
    print("=" * 60)
    
    # Get credentials from environment or user input
    databricks_host = os.getenv("DATABRICKS_HOST") or input("Databricks Workspace URL: ").strip()
    databricks_token = os.getenv("DATABRICKS_TOKEN") or input("Databricks Personal Access Token: ").strip()
    local_file = os.getenv("LOCAL_FILE", "TN_AI.py")
    databricks_path = os.getenv("DATABRICKS_PATH", "/Users/me@example.com/Tightening/TN_AI")
    
    if not databricks_host or not databricks_token:
        print("❌ Missing required credentials")
        return False
    
    # Normalize file path
    if not os.path.isabs(local_file):
        local_file = os.path.join(os.path.dirname(__file__), local_file)
    
    # Perform sync
    success = sync_to_databricks(
        databricks_host=databricks_host,
        databricks_token=databricks_token,
        local_file=local_file,
        databricks_path=databricks_path,
    )
    
    return success


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)

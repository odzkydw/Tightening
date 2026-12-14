#!/usr/bin/env python3
"""
Comprehensive sync tool for syncing the Tightening project (with bundle) to Databricks.
Supports:
- File-by-file upload via REST API
- Complete bundle deployment via Databricks CLI
- Environment configuration
"""

import os
import sys
import json
import base64
import subprocess
from pathlib import Path
from typing import Optional, Dict, List
import requests


class DatabricksSync:
    """Handle synchronization of project files and bundle to Databricks."""

    def __init__(self, host: str, token: str, root_path: str = "/Workspace/Bundles/tightening-anomaly-detection"):
        """Initialize Databricks sync client."""
        self.host = host.rstrip("/")
        if not self.host.startswith("https://"):
            self.host = f"https://{self.host}"
        self.token = token
        self.root_path = root_path
        self.headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }

    def test_connection(self) -> bool:
        """Test connection to Databricks workspace."""
        try:
            url = f"{self.host}/api/2.0/users/me"
            response = requests.get(url, headers=self.headers, timeout=10)
            if response.status_code == 200:
                user = response.json()
                print(f"✓ Connected to Databricks as: {user.get('user_name', 'Unknown')}")
                return True
            else:
                print(f"❌ Authentication failed: {response.status_code}")
                print(f"   Response: {response.text}")
                return False
        except requests.exceptions.RequestException as e:
            print(f"❌ Connection error: {e}")
            return False

    def upload_file(self, local_path: str, remote_path: str, overwrite: bool = True) -> bool:
        """Upload a single file to Databricks workspace."""
        try:
            if not os.path.exists(local_path):
                print(f"❌ File not found: {local_path}")
                return False

            with open(local_path, 'r', encoding='utf-8') as f:
                content = f.read()

            encoded_content = base64.b64encode(content.encode('utf-8')).decode('utf-8')

            url = f"{self.host}/api/2.0/workspace/import"
            payload = {
                "path": remote_path,
                "format": "SOURCE",
                "language": "PYTHON",
                "overwrite": overwrite,
                "content": encoded_content
            }

            response = requests.post(url, json=payload, headers=self.headers, timeout=30)

            if response.status_code == 200:
                print(f"✓ Uploaded: {local_path} → {remote_path}")
                return True
            else:
                print(f"❌ Upload failed: {remote_path}")
                print(f"   Status: {response.status_code}")
                print(f"   Response: {response.text}")
                return False

        except Exception as e:
            print(f"❌ Error uploading {local_path}: {e}")
            return False

    def sync_notebooks(self) -> bool:
        """Sync all notebooks to Databricks."""
        print("\n📓 Syncing notebooks...")
        notebooks_dir = Path("src/notebooks")

        if not notebooks_dir.exists():
            print(f"❌ Notebooks directory not found: {notebooks_dir}")
            return False

        success = True
        for notebook_file in notebooks_dir.glob("*.py"):
            remote_name = notebook_file.stem  # Remove .py extension
            remote_path = f"{self.root_path}/notebooks/{remote_name}"
            if not self.upload_file(str(notebook_file), remote_path):
                success = False

        return success

    def sync_configs(self) -> bool:
        """Sync configuration files."""
        print("\n⚙️ Syncing configuration files...")
        config_files = [
            ("databricks.yml", f"{self.root_path}/config/databricks.yml"),
            (".env.example", f"{self.root_path}/config/env.example"),
        ]

        success = True
        for local_file, remote_path in config_files:
            if os.path.exists(local_file):
                if not self.upload_file(local_file, remote_path):
                    success = False
            else:
                print(f"⚠ Config file not found: {local_file}")

        return success

    def sync_scripts(self) -> bool:
        """Sync utility scripts."""
        print("\n🔧 Syncing scripts...")
        script_files = [
            ("TN_AI.py", f"{self.root_path}/scripts/TN_AI.py"),
            ("sync_to_databricks.py", f"{self.root_path}/scripts/sync_to_databricks.py"),
        ]

        success = True
        for local_file, remote_path in script_files:
            if os.path.exists(local_file):
                if not self.upload_file(local_file, remote_path):
                    success = False
            else:
                print(f"⚠ Script not found: {local_file}")

        return success

    def deploy_bundle_via_cli(self, environment: str = "dev") -> bool:
        """Deploy complete bundle using Databricks CLI."""
        print(f"\n🚀 Deploying bundle via Databricks CLI (target: {environment})...")

        try:
            # Check if databricks CLI is available
            result = subprocess.run(["databricks", "--version"], capture_output=True, text=True, timeout=10)
            if result.returncode != 0:
                print("❌ Databricks CLI not found")
                print("   Install: pip install databricks-cli")
                return False

            # Set environment variables
            env = os.environ.copy()
            env['DATABRICKS_HOST'] = self.host
            env['DATABRICKS_TOKEN'] = self.token
            env['DATABRICKS_ROOT_PATH'] = self.root_path

            # Validate bundle
            print("   Validating bundle configuration...")
            result = subprocess.run(
                ["databricks", "bundle", "validate", "--config-file", "databricks.yml"],
                env=env,
                capture_output=True,
                text=True,
                timeout=60
            )
            if result.returncode != 0:
                print(f"❌ Bundle validation failed")
                print(f"   {result.stderr}")
                return False
            print("   ✓ Bundle configuration is valid")

            # Deploy bundle
            print(f"   Deploying to {environment}...")
            result = subprocess.run(
                ["databricks", "bundle", "deploy", "--config-file", "databricks.yml", "--target", environment],
                env=env,
                capture_output=True,
                text=True,
                timeout=300
            )
            if result.returncode != 0:
                print(f"❌ Bundle deployment failed")
                print(f"   {result.stderr}")
                return False

            print(f"✓ Bundle deployed successfully to {environment}")
            return True

        except subprocess.TimeoutExpired:
            print("❌ Deployment timeout")
            return False
        except Exception as e:
            print(f"❌ Error deploying bundle: {e}")
            return False

    def sync_all(self, deploy_bundle: bool = True, environment: str = "dev") -> bool:
        """Sync all files and optionally deploy bundle."""
        print("=" * 80)
        print("Tightening Anomaly Detection - Databricks Sync")
        print("=" * 80)

        # Test connection
        print("\n🔗 Testing Databricks connection...")
        if not self.test_connection():
            return False

        # Sync files
        all_success = True

        if not self.sync_notebooks():
            all_success = False

        if not self.sync_configs():
            all_success = False

        if not self.sync_scripts():
            all_success = False

        # Deploy bundle if requested
        if deploy_bundle:
            if not self.deploy_bundle_via_cli(environment):
                all_success = False

        # Summary
        print("\n" + "=" * 80)
        if all_success:
            print("✓ Sync completed successfully!")
            print("=" * 80)
            print(f"\nDeployed to: {self.root_path}")
            print("Next steps:")
            print("1. Go to Databricks workspace")
            print("2. Navigate to Workflows → Jobs")
            print("3. Find: tightening-anomaly-detection-job")
            print("4. Test run or view schedule")
            return True
        else:
            print("❌ Sync completed with errors")
            print("=" * 80)
            print("Please review the errors above and retry")
            return False


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(
        description="Sync Tightening project to Databricks workspace with bundle"
    )
    parser.add_argument(
        "--host",
        help="Databricks workspace URL",
        default=os.getenv("DATABRICKS_HOST")
    )
    parser.add_argument(
        "--token",
        help="Databricks Personal Access Token",
        default=os.getenv("DATABRICKS_TOKEN")
    )
    parser.add_argument(
        "--root-path",
        help="Root path in Databricks workspace",
        default=os.getenv("DATABRICKS_ROOT_PATH", "/Workspace/Bundles/tightening-anomaly-detection")
    )
    parser.add_argument(
        "--environment",
        choices=["dev", "prod"],
        default="dev",
        help="Deployment environment"
    )
    parser.add_argument(
        "--no-bundle",
        action="store_true",
        help="Skip bundle deployment (file sync only)"
    )

    args = parser.parse_args()

    # Validate inputs
    if not args.host:
        print("❌ Error: Databricks host URL is required")
        print("   Set DATABRICKS_HOST environment variable or use --host")
        sys.exit(1)

    if not args.token:
        print("❌ Error: Databricks token is required")
        print("   Set DATABRICKS_TOKEN environment variable or use --token")
        sys.exit(1)

    # Perform sync
    sync = DatabricksSync(args.host, args.token, args.root_path)
    success = sync.sync_all(
        deploy_bundle=not args.no_bundle,
        environment=args.environment
    )

    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()

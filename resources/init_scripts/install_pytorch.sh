#!/bin/bash
# Install PyTorch with CUDA support on Databricks cluster
# This script runs once during cluster initialization

set -e

echo "Installing PyTorch with CUDA support..."

# Install pip packages
pip install --upgrade pip
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118

echo "PyTorch installation completed"

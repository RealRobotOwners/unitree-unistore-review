#!/bin/sh
set -eu
cd "$(dirname "$0")"

mkdir -p dist
# Matches official unitree-app-templates packaging format
tar --exclude '__pycache__' -czvf dist/unitree_realrobotowners_review.tar.gz ./app metadata.yaml

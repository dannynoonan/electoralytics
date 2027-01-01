#!/usr/bin/env bash
# Deploy the latest `master` on GitHub to the shared server, from the laptop.
# The image is built on the server. The first run also clones the repo there.
#
#   ./deploy.sh
#   DEPLOY_HOST=ubuntu@1.2.3.4 ./deploy.sh
set -euo pipefail

host="${DEPLOY_HOST:-ubuntu@onlyphriends.com}" # the shared server; any of its names works

ssh "$host" 'set -e
  if [ ! -d /opt/electoralytics/.git ]; then
    sudo install -d -o ubuntu -g ubuntu /opt/electoralytics
    git clone --branch master https://github.com/dannynoonan/electoralytics.git /opt/electoralytics
  fi
  cd /opt/electoralytics
  git pull --ff-only
  docker compose up -d --build
  docker image prune -f'

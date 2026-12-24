#!/usr/bin/env bash
set -u
pod push "$(dirname "$0")/f6_images.py" scripts/
pod run 'cd $WORK_DIR && python3 scripts/f6_images.py J17 J13'
pod pull png "$(dirname "$0")/../tmp/f6pull"
ls -la "$(dirname "$0")/../tmp/f6pull/png"

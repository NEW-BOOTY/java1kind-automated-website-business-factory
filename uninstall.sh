#!/usr/bin/env bash
# Copyright © Devin B. Royal. All Rights Reserved.
DATA_DIR="${HOME}/.java1kind/wbf"
read -r -p "Remove all Automated Website Business Factory data and virtual environment? [y/N] " confirm
if [[ "$confirm" =~ ^[Yy]$ ]]; then
  ./stop.sh 2>/dev/null || true
  rm -rf "$DATA_DIR"
  echo "Automated Website Business Factory uninstalled."
fi
# Copyright © Devin B. Royal. All Rights Reserved.

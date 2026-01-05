#!/bin/bash

# usage: ./sync_mac.sh [push|pull]

if [ "$1" == "push" ]; then
    echo "☁️  Saving work from Mac to Cloud..."
    git add .
    git commit -m "WIP: Sync from Mac $(date)"
    git push origin main
    echo "✅  Done! Ready to pick up on PC."

elif [ "$1" == "pull" ]; then
    echo "⬇️  Loading work from Cloud to Mac..."
    git pull origin main
    # Re-install requirements just in case you added libraries on PC
    source venv/bin/activate
    pip install -r requirements.txt
    echo "✅  Mac is up to date!"

else
    echo "Usage: ./sync_mac.sh [push|pull]"
fi
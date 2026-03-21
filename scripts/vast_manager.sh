#!/bin/bash
set -e

# Configuration
VASTAI_SSH_KEY="${VASTAI_SSH_KEY:-~/.ssh/id_ed25519}"
REMOTE_DIR="/workspace"
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

# Helper: Check vastai
if ! command -v vastai &> /dev/null; then
    echo "Error: vastai CLI not found. Please activate your venv."
    exit 1
fi

get_ssh_info() {
    local instance_id="$1"
    vastai show instances --raw | python3 -c "
import sys, json
data = json.load(sys.stdin)
for i in data:
    if str(i['id']) == '$instance_id':
        print(f\"{i.get('ssh_host', '')} {i.get('ssh_port', '')}\")
        break
"
}

cmd_launch() {
    echo "Searching for budget-friendly GPU..."
    # Find a cheap instance (max $0.5/hr) with decent reliability
    # Using 'vastai search offers' format
    vastai search offers "dph<0.5 reliability>0.95" --raw | python3 -c "
import sys, json
data = json.load(sys.stdin)
if not data:
    print('No offers found')
    sys.exit(1)
data.sort(key=lambda x: x['dph_total'])
best = data[0]
print(best['id'])
" > .instance_id

    INSTANCE_ID=$(cat .instance_id)
    echo "Launching instance $INSTANCE_ID..."
    
    # Create instance with PyTorch image
    vastai create instance "$INSTANCE_ID" \
        --image pytorch/pytorch:2.1.0-cuda12.1-cudnn8-devel \
        --disk 20 \
        --ssh \
        --direct
        
    echo "Instance launched. ID: $INSTANCE_ID"
    echo "Waiting for instance to be ready..."
    sleep 10
    
    # Wait loop
    while true; do
        SSH_INFO=$(get_ssh_info "$INSTANCE_ID")
        SSH_HOST=$(echo "$SSH_INFO" | cut -d' ' -f1)
        if [[ -n "$SSH_HOST" ]]; then
            echo "Instance is ready at $SSH_HOST"
            break
        fi
        echo "Waiting..."
        sleep 5
    done
}

cmd_sync() {
    INSTANCE_ID=$1
    if [[ -z "$INSTANCE_ID" ]]; then
        echo "Usage: $0 sync <instance_id>"
        exit 1
    fi
    
    SSH_INFO=$(get_ssh_info "$INSTANCE_ID")
    SSH_HOST=$(echo "$SSH_INFO" | cut -d' ' -f1)
    SSH_PORT=$(echo "$SSH_INFO" | cut -d' ' -f2)
    
    if [[ -z "$SSH_HOST" ]]; then
        echo "Instance not found or not running."
        exit 1
    fi
    
    echo "Syncing code and data to $INSTANCE_ID..."
    
    # Sync safescore package, scripts, and data
    rsync -avz -e "ssh -p $SSH_PORT -o StrictHostKeyChecking=no" \
        "$PROJECT_DIR/safescore" \
        "$PROJECT_DIR/scripts" \
        "$PROJECT_DIR/training_data.csv" \
        "root@$SSH_HOST:$REMOTE_DIR/"
        
    echo "Installing dependencies on remote..."
    ssh -p "$SSH_PORT" -o StrictHostKeyChecking=no "root@$SSH_HOST" \
        "pip install pandas"
}

cmd_train() {
    INSTANCE_ID=$1
    if [[ -z "$INSTANCE_ID" ]]; then
        echo "Usage: $0 train <instance_id>"
        exit 1
    fi
    
    SSH_INFO=$(get_ssh_info "$INSTANCE_ID")
    SSH_HOST=$(echo "$SSH_INFO" | cut -d' ' -f1)
    SSH_PORT=$(echo "$SSH_INFO" | cut -d' ' -f2)
    
    echo "Running training on $INSTANCE_ID..."
    ssh -p "$SSH_PORT" -o StrictHostKeyChecking=no "root@$SSH_HOST" \
        "cd $REMOTE_DIR && python3 scripts/train.py"
        
    echo "Training complete."
}

cmd_pull() {
    INSTANCE_ID=$1
    if [[ -z "$INSTANCE_ID" ]]; then
        echo "Usage: $0 pull <instance_id>"
        exit 1
    fi
    
    SSH_INFO=$(get_ssh_info "$INSTANCE_ID")
    SSH_HOST=$(echo "$SSH_INFO" | cut -d' ' -f1)
    SSH_PORT=$(echo "$SSH_INFO" | cut -d' ' -f2)
    
    echo "Pulling models from $INSTANCE_ID..."
    mkdir -p "$PROJECT_DIR/models"
    
    rsync -avz -e "ssh -p $SSH_PORT -o StrictHostKeyChecking=no" \
        "root@$SSH_HOST:$REMOTE_DIR/models/" \
        "$PROJECT_DIR/models/"
        
    echo "Models synced to $PROJECT_DIR/models/"
}

cmd_destroy() {
    INSTANCE_ID=$1
    if [[ -z "$INSTANCE_ID" ]]; then
        echo "Usage: $0 destroy <instance_id>"
        exit 1
    fi
    
    echo "Destroying instance $INSTANCE_ID..."
    vastai destroy instance "$INSTANCE_ID"
    rm -f .instance_id
}

case "$1" in
    launch)
        cmd_launch
        ;;
    sync)
        cmd_sync "$2"
        ;;
    train)
        cmd_train "$2"
        ;;
    pull)
        cmd_pull "$2"
        ;;
    destroy)
        cmd_destroy "$2"
        ;;
    all)
        cmd_launch
        INSTANCE_ID=$(cat .instance_id)
        # Give it a moment for SSH to be truly up
        echo "Sleeping 15s for SSH startup..."
        sleep 15
        cmd_sync "$INSTANCE_ID"
        cmd_train "$INSTANCE_ID"
        cmd_pull "$INSTANCE_ID"
        cmd_destroy "$INSTANCE_ID"
        ;;
    *)
        echo "Usage: $0 {launch|sync|train|pull|destroy|all}"
        exit 1
        ;;
esac

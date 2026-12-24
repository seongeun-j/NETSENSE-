#!/usr/bin/env bash
set -euo pipefail

LOSS="${1:-0}"

case "$LOSS" in
    0|5|10) ;;
    *)
        echo "Usage: $0 {0|5|10}"
        exit 1
        ;;
esac

ip netns exec ns-monitor tc qdisc replace \
    dev veth-mon root netem loss random "${LOSS}%"

echo "===== PACKET LOSS: ${LOSS}% ====="
ip netns exec ns-monitor tc qdisc show dev veth-mon

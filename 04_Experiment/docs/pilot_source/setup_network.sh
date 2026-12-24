#!/usr/bin/env bash
set -euo pipefail

if [ "$(id -u)" -ne 0 ]; then
    echo "Run with sudo"
    exit 1
fi

modprobe sch_netem

for ns in ns-monitor ns-server; do
    if [ -n "$(ip netns pids "$ns" 2>/dev/null || true)" ]; then
        echo "ERROR: Active process in $ns"
        exit 1
    fi
done

ip netns del ns-monitor 2>/dev/null || true
ip netns del ns-server 2>/dev/null || true

ip netns add ns-monitor
ip netns add ns-server

ip link add veth-mon type veth peer name veth-srv

ip link set veth-mon netns ns-monitor
ip link set veth-srv netns ns-server

ip -n ns-monitor addr add 10.200.0.1/24 dev veth-mon
ip -n ns-server addr add 10.200.0.2/24 dev veth-srv

ip -n ns-monitor link set lo up
ip -n ns-server link set lo up

ip -n ns-monitor link set veth-mon up
ip -n ns-server link set veth-srv up

echo "===== NETWORK READY ====="
ip netns list
ip netns exec ns-monitor ping -c 3 10.200.0.2

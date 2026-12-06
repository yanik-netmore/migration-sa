#!/bin/sh

mac=$(cat /sys/class/net/eth0/address 2>/dev/null | tr '[:lower:]' '[:upper:]')
serial=$(echo "$mac" | sed 's/://g')
eui=$(uci get pktfwder.gateway.gateway_id 2>/dev/null | tr '[:lower:]' '[:upper:]')
[ -z "$eui" ] && [ -n "$serial" ] && eui="$(echo "$serial" | cut -c1-6)FFFE$(echo "$serial" | cut -c7-12)"
model=$(grep '^NAME=' /etc/os-release 2>/dev/null | sed 's/NAME=//' | tr -d '"' | head -n 1)
firmware=$(cat /etc/version 2>/dev/null || uname -r)
apn="NA"
apn=$(grep 'Set APN=' /mnt/data/lte_dbg.txt.last | tail -1 | awk -F'"' '{print $2}')
uptime=$(awk '{print int($1)}' /proc/uptime)
rat="NA"
rat=$(head -1 /opt/rat/VERSION)

echo "eui=$eui"
echo "serial=$serial"
echo "mac=$mac"
echo "firmware=$firmware"
echo "model=$model"
echo "apn=$apn"
echo "uptime=$uptime"
echo "rat_version=$rat"

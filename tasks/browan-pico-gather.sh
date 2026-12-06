#!/bin/sh

eui=$(uci get pktfwder.gateway.gateway_id | tr '[:lower:]' '[:upper:]')
serial=$(cat /sys/class/net/eth0/address | sed 's/://g' | tr '[:lower:]' '[:upper:]')
mac=$(/sbin/ifconfig eth0 | grep HWaddr | awk '{print $5}')
model=$(cat /etc/os-release | grep '^NAME=' | sed 's/NAME=//' | tr -d '"' | head -n 1)
firmware=$(cat /etc/version)
apn="NA"
apn=$(ps w |grep qu[e]ctel-CM | awk '{print $NF}')
uptime=$(cat /proc/uptime | awk '{print int($1)}')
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

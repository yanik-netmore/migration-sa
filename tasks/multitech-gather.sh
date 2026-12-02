#!/bin/bash -e

eui=$(mts-io-sysfs show lora/eui | sed 's/://g')
serial=$(mts-io-sysfs show device-id)
mac=$(/sbin/ifconfig eth0 | grep HWaddr | awk '{print $5}')
mlinux=$(cat /etc/issue | grep "^mLinux" | awk '{ print $2 }')
model=$(mts-io-sysfs show product-id)
apn=$(radio-cmd 'AT+CGDCONT?' | grep '\"IP\"' | awk -F',' '{gsub(/"/, "", $3); print $3}' | head -n 1)
uptime=$(cat /proc/uptime | awk '{print int($1)}')
rat=$([ ! -f /opt/rat/VERSION ] || head -n 1 /opt/rat/VERSION)

echo "eui=$eui"
echo "serial=$serial"
echo "mac=$mac"
echo "firmware=mLinux-${mlinux}"
echo "model=$model"
echo "apn=$apn"
echo "uptime=$uptime"
echo "rat_version=$rat"

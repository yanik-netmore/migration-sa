#!/bin/bash -e

eui=$(/usr/bin/sqlite3 "/tmp/commissioning.db" "SELECT Customer_Gateway_ID FROM Configuration")
serial=$(/usr/bin/sqlite3 "/tmp/commissioning.db" "SELECT Module_Serial_Number FROM Configuration")
tcode=$(/usr/bin/sqlite3 "/tmp/commissioning.db" "SELECT Module_Product_Code FROM Configuration")
mac=$(/sbin/ifconfig eth0 | grep HWaddr | awk '{print $5}')
bsp=$(head -n 1 /etc/tektelic-versions/tektelic-bsp-version | cut -d' ' -f2)
model=$(/usr/bin/sqlite3 '/tmp/commissioning.db' 'SELECT Module_Name FROM Configuration' | tr '[:upper:]' '[:lower:]' | tr ' ' '_')
apn=$(if [ -f /tmp/ConnectionManager.txt ]; then grep '^APN Name' /tmp/ConnectionManager.txt | awk -F':' '{print $2}'; else echo "NA"; fi)
uptime=$(cat /proc/uptime | awk '{print int($1)}')
rat=$([ ! -f /opt/rat/VERSION ] || head -n 1 /opt/rat/VERSION)

echo "eui=$eui"
echo "serial=${tcode}_${serial}"
echo "mac=$mac"
echo "firmware=BSP-$bsp"
echo "model=$model"
echo "apn=$apn"
echo "uptime=$uptime"
echo "rat_version=$rat"

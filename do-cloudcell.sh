#!/bin/bash

GWL='/home/ycawidro/dev/gateway-login/app/gateway-login.sh'
eui=$1

echo ===================================================================
echo ===================================================================
echo "RATID: $eui"
echo "curl"
$GWL $eui 'curl -k https://ks5.kawi.fr/sa/cloudgw/bs.sh -o /tmp/bs.sh'
echo "/tmp/bs.sh"
sleep 10
$GWL $eui 'sh /tmp/bs.sh'
sleep 10
echo "restart lora"
#~ $GWL $eui 'sv restart lora;sleep 5;tail -20  /var/log/station.log'
$GWL $eui 'sv restart lora'
echo ""
echo ""


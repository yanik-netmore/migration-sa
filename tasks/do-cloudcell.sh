#!/bin/bash

curl -k https://ks5.kawi.fr/sa/cloudgw/bs.sh -o /tmp/bs.sh
sh /tmp/bs.sh
sv restart lora
sleep 20
sv restart lora

#!/bin/bash -e

getBoardInfoProperty() {
    if command -v python > /dev/null; then
        cat /tmp/board_info.json | python -c "import sys, json; print(json.load(sys.stdin)$1)"
    else
        cat /tmp/board_info.json | python3 -c "import sys, json; print(json.load(sys.stdin)$1)"
    fi
}

eui=$(getBoardInfoProperty "['cpu']['EUI64']")
serial=$(getBoardInfoProperty "['cpu']['serial_number']")
mac=$(ifconfig eth0 | grep HWaddr | awk '{print $5}')
keros=$(getBoardInfoProperty "['cpu']['sw_version']" | cut -d'_' -f1)
model=$([ -f /usr/bin/fslotpreg ] && /usr/bin/fslotpreg getplatform || hostname | cut -d'-' -f2)
apn=$(gsmdiag.py | grep 'AccessPointName' | awk -F':' '$2 != "" {print $2; exit}')
uptime=$(cat /proc/uptime | awk '{print int($1)}')
rat=$([ ! -f /user/rat/VERSION ] || head -n 1 /user/rat/VERSION)

echo "eui=$eui"
echo "serial=$serial"
echo "mac=$mac"
echo "firmware=KerOS-${keros}"
echo "model=$model"
echo "apn=$apn"
echo "uptime=$uptime"
echo "rat_version=$rat"


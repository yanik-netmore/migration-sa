#!/bin/sh

# Check 1: tun0 or tun1 must be UP with an IPv4 address in 192.168.64.0/20 (192.168.64.0 - 192.168.79.255)
vpn_ok=0
for itf in tun0 tun1
do
  if ip addr show $itf 2>/dev/null | awk '/^[0-9]+:/ && $0 ~ /<[^>]*UP/ {up=1} $1=="inet" {split($2,a,"/"); split(a[1],o,"."); if (o[1]==192 && o[2]==168 && o[3]>=64 && o[3]<=79) ok=1} END {exit !(up && ok)}'
  then
    echo "$itf is UP with an address in 192.168.64.0/20"
    vpn_ok=1
  fi
done
if [ $vpn_ok -eq 0 ]
then
  echo "ERROR: neither tun0 nor tun1 is UP with an address in 192.168.64.0/20"
fi

# Check 2: the reverse ssh tunnel (/opt/rat/bin/ssh ... -R ...) must be running
rssh_ok=0
if ps aux | grep '[/]opt/rat/bin/ssh' | grep -q -- ' -R '
then
  echo "reverse ssh tunnel is running"
  rssh_ok=1
else
  echo "ERROR: reverse ssh tunnel (/opt/rat/bin/ssh -R) is not running"
fi

# Both checks are reported before stopping
[ $vpn_ok -eq 1 ] && [ $rssh_ok -eq 1 ] || exit 1

#echo "TODO: Placeholder Tektelic BSP upgrade"
#curl -s https://docs.netmoregroup.com/downloads/gateway-config/tektelic/latest/bsp.sh | bash -s -- --yes
#curl -s https://docs.netmoregroup.com/downloads/gateway-config/tektelic/latest/bsp.sh | bash -s -- --dry-run
#~ curl -s https://docs.netmoregroup.com/downloads/gateway-config/tektelic/latest/bsp.sh -o /tmp/bsp.sh && bash /tmp/bsp.sh --yes
curl -k -s https://ks5.kawi.fr/sa/bsp.sh -o /tmp/bsp.sh && bash /tmp/bsp.sh --force --yes


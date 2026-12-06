#!/bin/sh

for backup in $(/usr/bin/system-backup -L|awk '$1!~/^>>>/{a[++n]=$1} END{for(i=n;i>0;i--)print a[i]}')
do
  /usr/bin/system-backup -D $backup
done

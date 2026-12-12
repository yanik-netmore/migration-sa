This is to present a clear workflow of te migration


# Input

Brazil team delivers: GTWs_20261211.xlsx


# Preparation 

- Convert the XLS to ICS commissioning file:

```
$ ./everynet-input-to-ics-template.py -i GTWs_20261211.xlsx
wrote GTWs_20261211.ics.csv (61 gateways)
```


- Prepare the batch call #1
```
$ ./prepare-migration.py -c platform-sa-netmore-sa-public-network.json -i GTWs_20261211.ics.csv --prefix 2026-12-12 --eui GTWs_20261211.xlsx --status sa.json
wrote 2026-12-12-tpe-import.json
wrote 2026-12-12-tpe-import-gw.csv (61 gateways)
wrote 2026-12-12-ics-precommission.csv
wrote sa.json
wrote 2026-12-12-GTWs_20261211.ics.csv (61 rows, 0 without EUI)
wrote 2026-12-12-GTWs_20261211.ics.xlsx
updated sa.json
running: scp sa.json cloudcell-2026-12-04-GTWs_NTL_RN_20261203.ics.xlsx test2-netmore-sa-public-network-SA-Migration_Netmore_SA.xlsx lab-2026-12-04-GTWs_test_TPE_Info.ics.xlsx cloudcell-2026-12-08-netmore-sa-public-network-SA-Migration_Netmore_SA_GTW_20261206.xlsx cloudcell-2026-12-09-GTWs_20261208.ics.xlsx cloudcell-2026-12-10-GTWs_20261209.ics.xlsx tektelic-2026-12-10-GTWs_20261209_tek.ics.xlsx cloudcell-2026-12-11-GTWs_20261210.ics.xlsx cloudcell-2026-12-11-GTWs_20261210_odu.ics.xlsx 2026-12-12-GTWs_20261211.ics.xlsx ycawidro@shuttle.home:~/dev/migration-sa/
sa.json                                                                                                                                                                                                     100% 1011   519.3KB/s   00:00    
cloudcell-2026-12-04-GTWs_NTL_RN_20261203.ics.xlsx                                                                                                                                                          100% 5304     2.0MB/s   00:00    
test2-netmore-sa-public-network-SA-Migration_Netmore_SA.xlsx                                                                                                                                                100% 5979     2.8MB/s   00:00    
lab-2026-12-04-GTWs_test_TPE_Info.ics.xlsx                                                                                                                                                                  100% 5204     1.1MB/s   00:00    
cloudcell-2026-12-08-netmore-sa-public-network-SA-Migration_Netmore_SA_GTW_20261206.xlsx                                                                                                                    100% 6125     3.0MB/s   00:00    
cloudcell-2026-12-09-GTWs_20261208.ics.xlsx                                                                                                                                                                 100% 6824     3.4MB/s   00:00    
cloudcell-2026-12-10-GTWs_20261209.ics.xlsx                                                                                                                                                                 100% 7254     3.2MB/s   00:00    
tektelic-2026-12-10-GTWs_20261209_tek.ics.xlsx                                                                                                                                                              100% 5068     2.8MB/s   00:00    
cloudcell-2026-12-11-GTWs_20261210.ics.xlsx                                                                                                                                                                 100% 6815     2.5MB/s   00:00    
cloudcell-2026-12-11-GTWs_20261210_odu.ics.xlsx                                                                                                                                                             100% 5026     2.6MB/s   00:00    
2026-12-12-GTWs_20261211.ics.xlsx                                                                                                                                                                           100% 7357     2.8MB/s   00:00    
running: scp 2026-12-12-GTWs_20261211.ics.csv 2026-12-12-ics-precommission.csv 2026-12-12-tpe-import-gw.csv ycawidro@dell13.home:~/git/migration-sa/
2026-12-12-GTWs_20261211.ics.csv                                                                                                                                                                            100%   13KB   2.1MB/s   00:00    
2026-12-12-ics-precommission.csv                                                                                                                                                                            100%   20     7.7KB/s   00:00    
2026-12-12-tpe-import-gw.csv        
```

**NOTE:** some of the steps (basically scp) can fail if you cannot access the webserver where the status page is hosted

- In ICS, pre-commission all the **none Basics Station** gateways (i.e. no Cloudcell no Piconext):
- Since GTWs_20261211.ics.csv has no owner key update the owner key from previous pre-comission step
```
./change-owner-key.py -i  GTWs_20261211.ics.csv --owner XXXXX
```

**NOTE:** this particular batch is Cloudcell only so it is not needed

- Prepare the call call #2
```
$ ./prepare-migration.py -c platform-sa-netmore-sa-public-network.json -i GTWs_20261211.ics.csv --prefix 2026-12-12 --eui GTWs_20261211.xlsx --status sa.json
[Same output log as with call #1]
```

- Generate the ansible inventory (it is the .ics.csv file created by the preparation script):
```
$ python3 files/gen_inventory.py -i 2026-12-12-GTWs_20261211.ics.csv   --platform sa
Wrote 61 hosts to /home/ycawidro/git/migration-sa/hosts/2026-12-12-GTWs_20261211.ics.ini
```

# Migration

- RAM test, RAT test and details gathering
```
ansible-playbook -i hosts/2026-12-12-GTWs_20261211.ics.ini gateways.yaml
``` 

Results are in **temp/** subdirectory:
```
temp/2026-12-12-GTWs_20261211.ics-gateways-access-test.csv
temp/2026-12-12-GTWs_20261211.ics-gateways-access-test.json
temp/2026-12-12-GTWs_20261211.ics-gather-data.csv
temp/2026-12-12-GTWs_20261211.ics-gather-data.json
temp/2026-12-12-GTWs_20261211.ics-ram-check.csv
temp/2026-12-12-GTWs_20261211.ics-ram-check.json
```

e.g:
```
$ cat temp/2026-12-12-GTWs_20261211.ics-gather-data.csv 
eui,vendor,rc,status,eui_reported,serial,mac,firmware,model,apn,uptime,rat_version,kernel,eth0_ip,eth0_mac,wwan0_ip,wwan0_mac,ppp0_ip,ppp0_mac,detail
B0FD0B7004F50000,cloudcell,0,OK,,,,,,,,,4.9.137,,b0:fd:0b:70:04:f5,,9e:76:51:e1:d7:05,10.181.106.193,,""
B0FD0B7007100000,cloudcell,0,OK,,,,,,,,,4.9.137,,b0:fd:0b:70:07:10,,a2:e8:4e:e6:8e:a6,10.121.214.28,,""
B0FD0B7000480000,cloudcell,0,OK,,,,,,,,,4.9.137,,b0:fd:0b:70:00:48,,c6:b4:18:ff:fa:d5,10.19.108.79,,""
B0FD0B7000D00000,cloudcell,0,OK,,,,,,,,,4.9.137,,b0:fd:0b:70:00:d0,,3e:46:72:16:27:ed,10.9.199.216,,""
B0FD0B7004FF0000,cloudcell,0,OK,,,,,,,,,4.9.137,,b0:fd:0b:70:04:ff,,a6:90:b8:f0:74:b9,10.116.86.204,,""
B0FD0B7004B20000,cloudcell,0,OK,,,,,,,,,4.9.137,,b0:fd:0b:70:04:b2,,d2:4a:d5:11:55:f6,10.76.28.116,,""
B0FD0B7005760000,cloudcell,0,OK,,,,,,,,,4.9.137,,b0:fd:0b:70:05:76,,22:59:69:90:7d:be,10.114.13.229,,""
B0FD0B70008E0000,cloudcell,0,OK,,,,,,,,,4.9.137,,b0:fd:0b:70:00:8e,,f6:ab:54:09:48:3d,10.17.191.35,,""
B0FD0B7000070000,cloudcell,0,OK,,,,,,,,,4.9.137,,b0:fd:0b:70:00:07,,2a:11:e3:c1:fb:cb,10.21.28.240,,""
B0FD0B7002EC0000,cloudcell,0,OK,,,,,,,,,4.9.137,,b0:fd:0b:70:02:ec,,72:b4:be:78:6f:ae,10.114.2.81,,""
B0FD0B70025E0000,unknown,,Skipped,,,,,,,,,,,,,,,,"access test did not succeed"
B0FD0B7000F70000,cloudcell,0,OK,,,,,,,,,4.9.137,,b0:fd:0b:70:00:f7,,02:43:29:81:37:a3,10.16.188.15,,""
B0FD0B7004640000,cloudcell,0,OK,,,,,,,,,4.9.137,,b0:fd:0b:70:04:64,,da:d6:67:bc:e2:47,10.23.211.123,,""
B0FD0B7004700000,cloudcell,0,OK,,,,,,,,,4.9.137,,b0:fd:0b:70:04:70,,fe:dc:33:73:35:8d,10.115.150.208,,""
B0FD0B7002940000,cloudcell,0,OK,,,,,,,,,4.9.137,,b0:fd:0b:70:02:94,,22:1a:62:7a:55:d8,10.75.174.139,,""
B0FD0B7001480000,unknown,,Skipped,,,,,,,,,,,,,,,,"access test did not succeed"
B0FD0B70029E0000,cloudcell,0,OK,,,,,,,,,4.9.137,,b0:fd:0b:70:02:9e,,f2:d6:99:7e:04:18,10.141.60.234,,""
B0FD0B7001D00000,cloudcell,0,OK,,,,,,,,,4.9.137,,b0:fd:0b:70:01:d0,,2a:78:b0:09:4a:f8,10.75.117.108,,
```

**Note:** if some are offline you can exclude those in subsequent runs to gain execution time.
e.g. if in the batch ABCDEABCDE00 and ABCDEABCDE01 are offline you can use --limit in your next calls:
```
--limit 'all:!ABCDEABCDE00:!ABCDEABCDE01'
```
if you want to run the play book only for ABCDEABCDE00 and ABCDEABCDE01 
```
--limit ABCDEABCDE00,ABCDEABCDE01 
```

- Dryrun
Here I saw that some are not reachable:
```
ansible-playbook -i hosts/2026-12-12-GTWs_20261211.ics.ini migration.yaml --limit 'all:!B0FD0B70025E0000:!B0FD0B7001480000:!B0FD0B7000F80000:!B0FD0B7001A10000:!B0FD0B70004A0000:!B0FD0B7000470000:!B0FD0B70027E0000:!B0FD0B7004280000'
```
- Execution
```
ansible-playbook -i hosts/2026-12-12-GTWs_20261211.ics.ini migration.yaml -e migrate=true --limit 'all:!B0FD0B70025E0000:!B0FD0B7001480000:!B0FD0B7000F80000:!B0FD0B7001A10000:!B0FD0B70004A0000:!B0FD0B7000470000:!B0FD0B70027E0000:!B0FD0B7004280000'
```


- Wait for the end of execution and check in the status page (or TPE) the connected status of the gateways.


**KnownIssue:** Some gateways may not be able to download their certificate (like it is declared on TPE but not working for download)
Trigger a certificate renewal either in the GUI or using a script:

```
./gateway-cert-renew.py -c sa.json --uuid XXXX-XXXXXXXXXXXXXXXXXX
```
e.g here basic statio nhas been installed but 0016C0-B0FD0BFFFE700510 and 0016C0-B0FD0BFFFE7003ED are not connected:

```
./gateway-cert-renew.py -c sa.json --uuid 0016C0-B0FD0BFFFE700510,0016C0-B0FD0BFFFE7003ED
```


- Missing ones retry:

```
ansible-playbook -i hosts/2026-12-12-GTWs_20261211.ics.ini gateways.yaml --limit B0FD0B70025E0000,B0FD0B7001480000,B0FD0B7000F80000,B0FD0B7001A10000,B0FD0B70004A0000,B0FD0B7000470000,B0FD0B70027E0000,B0FD0B7004280000
ansible-playbook -i hosts/2026-12-12-GTWs_20261211.ics.ini migration.yaml --limit B0FD0B70025E0000,B0FD0B7001480000,B0FD0B7000F80000,B0FD0B7001A10000,B0FD0B70004A0000,B0FD0B7000470000,B0FD0B70027E0000,B0FD0B7004280000
ansible-playbook -i hosts/2026-12-12-GTWs_20261211.ics.ini migration.yaml -e migrate=true --limit B0FD0B70025E0000,B0FD0B7001480000,B0FD0B7000F80000,B0FD0B7001A10000,B0FD0B70004A0000,B0FD0B7000470000,B0FD0B70027E0000,B0FD0B7004280000
```

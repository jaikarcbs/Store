#!/usr/bin/env bash

#check=$(curl -s -w "%{http_code}\n" -L "http://127.0.0.1:8983/solr/#/" -o /dev/null)
check=$(curl -s -o /dev/null -I -w '%{http_code}' "http://127.0.0.1:8983/solr/admin/cores?action=STATUS")

if [ "$check" -eq 200 ]
then
#  Service is online
  echo "Service is online"
  echo "Solr Running in 8983"
  exit 0
else
#  Service is offline or not working correctly
  echo "Service is offline or not working correctly"
  echo "Restarting Solr server in port 8983"
#  /home/example-store/solr-8.2.0/bin/solr stop -p 8983
#  sleep 2s
#  /home/example-store/solr-8.2.0/bin/solr start -p 8983
#  restart command itself manages stoping and starting service
  /home/example-store/solr-8.2.0/bin/solr restart -p 8983
  exit 1
fi

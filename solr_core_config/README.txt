place file security.json in folder solr-8.2.0/server/solr/ 
 
run curl commands to create user role and permission for solr authorization

update solr_user and solr_pass in settings.py
sorl_user = guest_user_name
solr_pass = guest_password

not expose solr to outside world set localhost as host in server/etc/jetty-http.xml

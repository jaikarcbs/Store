#!/usr/bin/env python

# https://pypi.python.org/pypi/JayDeBeApi/

import jaydebeapi
import sys

if __name__ == '__main__':
    # jdbc_url = "jdbc:solr://localhost:8983?collection=dmp_live"
    # driverName = "org.apache.solr.client.solrj.io.sql.DriverImpl"
    jdbc_url = "jdbc:mysql://127.0.0.1:3306/dmp_db"
    driverName = "com.mysql.jdbc.Driver"
    statement = 'select id, title from products limit 10'

    conn = jaydebeapi.connect(jclassname=driverName, url=jdbc_url, driver_args={'user': "root", 'password': "password"})
    curs = conn.cursor()
    curs.execute(statement)
    print(curs.fetchall())

    conn.close()

    sys.exit(0)

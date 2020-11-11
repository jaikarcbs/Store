import pandas as pd
import re

import os
from django.conf import settings

def run():
	dt = open(os.path.join(settings.BASE_DIR, 'customerscan.dat'), 'r')
	str_dts = dt.read().split("\n")

	header_row = str_dts[0]
	scan_data_row = str_dts[1]
	footer_row = str_dts[2]

	header_dict={
	"Data Type":header_row[:10].strip(),
	"Data Version":header_row[10:20].strip(),
	"Batch Id":header_row[20:70].strip(),
	"Expected Records":int(header_row[70:80].strip()),
	"Transmission Date":header_row[80:88].strip(),
	"Transmission Time":header_row[88:94].strip(),
	"Source Network Address":header_row[94:114].strip(),
	}
	print(header_dict,"header_dict")
	scan_data_dict={
	"Data Type":scan_data_row[:10].strip(),
	"Data Version":scan_data_row[10:20].strip(),
	"Filler":scan_data_row[20:34].strip(),
	"Customers Reference":scan_data_row[34:54].strip(),
	"Alternative Reference":scan_data_row[54:74].strip(),
	"Parcel Number":int(scan_data_row[74:78].strip()),
	"Scan Date":scan_data_row[78:86].strip(),
	"Scan Time":scan_data_row[86:92].strip(),
	"LocationCode":scan_data_row[92:96].strip(),
	"Location":scan_data_row[96:126].strip(),
	"ScanTypeCode":scan_data_row[126:130].strip(),
	"ScanType":scan_data_row[130:155].strip(),
	"ShipmentNumber":scan_data_row[155:195].strip(),
	
	}
	print(scan_data_dict,"scan_data_dict")
	footer_dict={
	"Data Type":footer_row[:10].strip(),
	"Data Version":footer_row[10:20].strip(),
	"Actual Records":int(footer_row[20:30].strip()),
	}
	print(footer_dict,"footer_dict")


	# table = "F:\customerscansF00001021052020161501.dat"

	# data

	# data = pd.read_table(table)
	# len((data.axes[1]))

	# data_2 = data.iloc[1,0]
	# data = data.iloc[0,0]

	# data = re.sub(' (?! )', '', data)

	# data = data.split()

	# data_2 = data_2.split()


	# data_type_vesrion = data[0]

	# data_percel = data[3]

	# del data[0]
	# del data[2]


	# name = ['cstmr ref', 'alt ref']


	# res = {} 
	# for key in name: 
	#     for value in data: 
	#         res[key] = value 
	#         data.remove(value) 
	#         break

	# res['data type'] = data_type_vesrion[:8]
	# res['data version'] = data_type_vesrion[8:]




	# res['percel number'] = data_percel[:4]
	# res['scan date'] = data_percel[4:12]
	# res['scan time'] = data_percel[12:18]
	# res['location code'] = data_percel[18:22]



	# print(res)






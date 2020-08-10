from myutils.shipstation import ShipStation, ShipStationOrder,ShipStationItem, ShipStationAddress
import json

def run():
	shipstation = ShipStation(key="c87c1deac55a46d4bd82be8c48f8d20e", secret="aafc37acdca845a8b6b3291101313ca5", debug=False)
	r = shipstation.fetch_orders()
	print(r.json())
	


 	# file = 
  #   csvfile = file.read().decode('utf-8')
  #   reader = csv.reader(io.StringIO(csvfile), delimiter=',')
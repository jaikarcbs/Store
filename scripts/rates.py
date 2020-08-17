import requests
import json

key="c87c1deac55a46d4bd82be8c48f8d20e"
secret="aafc37acdca845a8b6b3291101313ca5"
# url = "https://ssapi.shipstation.com/shipments/getrates"

payload = json.dumps(
{
  "carrierCode": "fedex",
  "serviceCode": None,
  "packageCode": None,
  "fromPostalCode": "78703",
  "toState": "DC",
  "toCountry": "US",
  "toPostalCode": "20500",
  "toCity": "Washington",
  "weight": {
    "value": 3,
    "units": "ounces"
  },
  "dimensions": {
    "units": "inches",
    "length": 7,
    "width": 5,
    "height": 6
  },
  "confirmation": "delivery",
  "residential": False
}
)
headers = {
  'Content-Type': 'application/json'
}
# def run():
#     response = requests.post(url, auth=(key, secret), headers=headers, data=payload)

#     # response = requests.request("GET", url, headers=headers, data = payload)
#     print(response)
#     print(response.text.encode('utf8'))
#     # services_list = []
#     # response = response.json()
#     # for resp in response:
#     #   carrier_code = resp.get('code')
#     #   if carrier_code:
#     #       service_url = "https://ssapi.shipstation.com/carriers/listservices?carrierCode={0}".format(carrier_code)
#     #       services = requests.get(service_url, auth=(key, secret), data=payload)
#     #       # print(services.json())
#     #       for serv in services.json():
#     #           services_list.append(serv)
#     # print(services_list)


key="c87c1deac55a46d4bd82be8c48f8d20e"
secret="aafc37acdca845a8b6b3291101313ca5"

def run():
    url = "https://ssapi.shipstation.com/webhooks"
    carriers = requests.get(url, auth=(key, secret), params=payload)
    carriers = carriers.json()
    print(carriers,'dkdk')
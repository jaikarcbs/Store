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
# headers = {
#   'Content-Type': 'application/json'
#   "Authorization: Bearer"+ token
# }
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

d = {"grant_type" : "client_credentials"}
h = {"Accept": "application/json", "Accept-Language": "en_US"}

# cid = "AV9dS1ZGeV-k44KFFSgG2UPF8Wh5j2RqaaqXmPYu8MYKr74nybQIhSSTqWEAc3uoD8VZO13bpCVi-dvc"
# secret = "EPbFPPshFvJjVZ3sO7Uf-eGKvWRF3ubA3oGROR-h_S9gVNMdbbZtKRuJHkDqrAuHtrdoTrbLFlRaR_qu"
cid = "AYSw4iifDGFW_A-V_6LLvGDuJHaCXaW2lHH2_ToXekughY8zSdZW4y41xcdzM7zhxk912ORmf16lEPLu"
secret = "EBPKOb02-ODEPmjBOMQCM1wws_sWz4Bz9JRGgTBPlnXYilSFjD8Ej_MSlUJMCbse7vx03WOoFeSuXf0s"
sb_token_url = "https://api.sandbox.paypal.com/v1/oauth2/token"
token_url = "https://api.paypal.com/v1/oauth2/token"
def run():
  
    r = requests.post(sb_token_url, auth=(cid, secret), headers=h, data=d).json()
    access_token = r['access_token']
    # print(r)
    print(access_token)
    token =  "Bearer "+ access_token
    headers = {
      'Content-Type': 'application/json',
    }
    print(headers)
    self_get = "https://api.sandbox.paypal.com/v2/checkout/orders/4YG17370FU9840240"
    get = requests.get(self_get, auth=(cid, secret), headers=headers)
    print(get,'kddddddddddd',get.json())
    url = "https://api.sandbox.paypal.com/v2/payments/authorizations/9K344504PD3460627/capture"
    capture = requests.post(url, auth=(cid, secret), headers=headers)
    print(capture,'--')
    print(capture.text.encode('utf8'))
    print(capture.status_code)
    # print(capture.json(),'--')
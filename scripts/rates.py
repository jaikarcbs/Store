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

cid = "AV9dS1ZGeV-k44KFFSgG2UPF8Wh5j2RqaaqXmPYu8MYKr74nybQIhSSTqWEAc3uoD8VZO13bpCVi-dvc"
secret = "EPbFPPshFvJjVZ3sO7Uf-eGKvWRF3ubA3oGROR-h_S9gVNMdbbZtKRuJHkDqrAuHtrdoTrbLFlRaR_qu"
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
      'Authorization':token
    }
    print(headers)
    # https://api.sandbox.paypal.com/v2/checkout/orders/9HV604697J499880G
    url = "https://api.sandbox.paypal.com/v2/checkout/orders/9HV604697J499880G"
    capture = requests.get(url, headers=h)
    print(capture,'--')
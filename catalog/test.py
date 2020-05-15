import pytest
from django.urls import reverse

from rest_framework import status
from rest_framework.test import APITestCase

class CatalogTests(APITestCase):
    @pytest.mark.django_db
    def test_retrieve_city_list(self):
        """
        test
        """
        url = reverse('api-city-list')
        response = self.client.get(url, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)


        self.assertTrue(len(response.data) > 0)

    @pytest.mark.django_db
    def test_retrieve_city(self):
        """
        test
        """
        # url = reverse('api-city-list')
        response = self.client.get('/api/city/34/', format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.assertIsNotNone(response.data )


    @pytest.mark.django_db
    def test_retrieve_vendor_list_by_city(self):
        """
        test
        """
        # url = reverse('api-city-list')
        response = self.client.get('/api/city/34/vendor/', format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.assertIsNotNone(response.data )
        # self.assertEqual([],response.data )

    @pytest.mark.django_db
    def test_retrieve_state_list(self):
        """
        test
        """
        url = reverse('api-state-list')
        response = self.client.get(url, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)


        self.assertTrue(len(response.data) > 0)

    @pytest.mark.django_db
    def test_retrieve_state(self):
        """
        test
        """
        # url = reverse('api-city-list')
        response = self.client.get('/api/state/KA/', format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.assertIsNotNone(response.data )

    @pytest.mark.django_db
    def test_retrieve_token(self):
        """
        test
        """
        # url = reverse('api-city-list')
        response = self.client.post('/api/token/', data= {'username': 'hemanth', 'password': 'asdf'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.assertEquals(response.data, {'token' : '52d584f1ea9e7319966e4cdc0694824e29ec0250'} )


    @pytest.mark.django_db
    def test_retrieve_token_user_does_not_exist(self):
        """
        test
        """
        # url = reverse('api-city-list')
        response = self.client.post('/api/token/', data= {'username': 'hemantha', 'password': 'asdf'})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        self.assertIn('non_field_errors', response.data )

    @pytest.mark.django_db
    def test_retrieve_token_pwd_invalid(self):
        """
        test
        """
        # url = reverse('api-city-list')
        response = self.client.post('/api/token/', data= {'username': 'hemanth', 'password': 'asdfasdf'})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        self.assertIn('non_field_errors', response.data )

    @pytest.mark.django_db
    def test_retrieve_token_user_empty(self):
        """
        test
        """
        # url = reverse('api-city-list')
        response = self.client.post('/api/token/', data= {'username': '', 'password': ''})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        self.assertIn('username', response.data )
        self.assertIn('password', response.data )


    @pytest.mark.django_db
    def test_retrieve_landing_page(self):
        """
        test
        """
        # url = reverse('api-city-list')
        self.client.credentials(HTTP_AUTHORIZATION='Token 52d584f1ea9e7319966e4cdc0694824e29ec0250' )
        response = self.client.get('/api/landing_page/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('product_ranges' , response.data)
        self.assertIn('brand_ranges' , response.data)
        self.assertIn('category_ranges' , response.data)
        self.assertIn('banner_ranges' , response.data)
        # self.assertIn('producjt_ranges' , response.data)
        # self.assertIn('product_ranges' , response.data)
        # self.assertIn('username', response.data )
        # self.assertIn('password', response.data )

    @pytest.mark.django_db
    def test_retrieve_landing_page_no_token(self):
        """
        test
        """
        # url = reverse('api-city-list')
        self.client.credentials()
        response = self.client.get('/api/landing_page/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    @pytest.mark.django_db
    def test_userprofile_register(self):
        """
        test
        """
        # url = reverse('api-city-list')
        # self.client.credentials()
        data  = {
            "user" : {
            "username" : "q01c8q9e26tjoz6i"  ,
            "password" : "asdfasdf" ,

              "email": "q01c8q9e26tjoz6i@my10minutemail.com"

            },
              "email": "q01c8q9e26tjoz6i@my10minutemail.com",
              "phone": "1234567890",
              "city":  "http://testserver/api/city/35/",
              "city_soundex_code": "",
              "registered_year_code": "",
              "is_doctor": "",
              "doctor_registration_no": "",
              "shipping_name": "",
              "shipping_address_1": "",
              "shipping_address_2": "",
              "shipping_state": "",
              "shipping_city": "",
              "shipping_city2": "",
              "shipping_country": "",
              "shipping_zip": "",
              "billing_name": "",
              "billing_address_1": "",
              "billing_address_2": "",
              "billing_state": "",
              "billing_city": "",
              "billing_city2": "",
              "billing_country": "",
              "billing_zip": "",
              "nth_customer_in_city": "0",
              "preferred_vendors": [{"vendor": "http://testserver/api/vendor/1/"}]
        }
        response = self.client.post('/api/userprofile/register/' , data , format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)



    @pytest.mark.django_db
    def test_retrieve_token2(self):
        """
        test
        """
        # url = reverse('api-city-list')
        response = self.client.post('/api/token/', data= {'username': 'q01c8q9e26tjoz6i', 'password': 'asdfasdf'})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


    @pytest.mark.django_db
    def test_update_userprofile_address(self):
        """
        test
        """
        # url = reverse('api-city-list')
        self.client.credentials(HTTP_AUTHORIZATION='Token 52d584f1ea9e7319966e4cdc0694824e29ec0250' )
        data = {

          "shipping_name": "k",
          "shipping_address_1": "#8,2nd main,1st cross",
          "shipping_address_2": "balajinagar, s.g.palya,",
          "shipping_state": "http://127.0.0.1:8000/api/state/KA/",
          "shipping_city": "",
          "shipping_city2": "bangalore",
          "shipping_country": "India",
          "shipping_zip": "560029",
          "billing_name": "k",
          "billing_address_1": "#8,2nd main,1st cross",
          "billing_address_2": "balajinagar, s.g.palya,",
          "billing_state": "http://127.0.0.1:8000/api/state/KA/",
          "billing_city": "",
          "billing_city2": "bangalore",
          "billing_country": "India",
          "billing_zip": "560029",

        }
        response = self.client.post('/api/userprofile/address/', data= data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)






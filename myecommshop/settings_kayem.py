#!/usr/bin/env python
# -*- coding: utf-8 -*-
# Build paths inside the project like this: os.path.join(BASE_DIR, ...)
import os

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
# need to set this to true in prod env
# ENABLE_SSL = False
# import os
# PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
# STATIC_ROOT = os.path.join(PROJECT_DIR, '/static')
# Quick-start development settings - unsuitable for production
# See https://docs.djangoproject.com/en/1.7/howto/deployment/checklist/
# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = '182#7+xr7xo9-@dgj9jaxy%tj&^4)e1pmdqf*$_oag1rc^rrj-'
# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = False
# TEMPLATE_DEBUG =False
ALLOWED_HOSTS = ['127.0.0.1', '172.16.60.24', '49.206.30.73']
ADMINS = (('hemanth', 'hemanthkumarc@gmail.com'), )
MANAGERS = (('hemanth', 'hemanthkumarc@gmail.com'), )
EMAIL_SUBJECT_PREFIX = "[wyorgstore.com] "

INSTALLED_APPS = (
    'django_starfield',
    'dal',
    'dal_select2',
    'simple_history',
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.flatpages',
    'django_comments',
    'django.contrib.sites',
    'django.forms',
    'corsheaders',
    'toastmessage',
    'haystack',
    # 'admin_dashboard',
    'ajax_select',
    'catalog',
    'myutils',
    'cart',
    'checkout',
    'accounts',
    'search',
    'stats',
    # 'debug_toolbar',
    'django_extensions',
    'mptt',
    'django_mptt_admin',  # not required, have to remove
    'support',
    'customercredit',
    'company',
    'crispy_forms',
    'mathfilters',
    'wishlist',
    # 'offers',
    'emailtemplate',
    'facetednav',
    'tinymce',
    'banner',
    'importcsv',
    # 'widget_party',
    'markdown_deux',
    # 'multiuploader',
    # 'sslserver',
    'easy_select2',
    'coupon',
    'cachalot',
    'tagging',
    'zinnia',
    'wkhtmltopdf',
    'rest_framework',
    'rest_framework.authtoken',
    # 'rest_framework_swagger',
    # 'rest_auth',
    'dashboard',
    'djoser',
    'rest_framework_docs',
    # 'dental_labs',
    'executive',
    'captcha',
    'django_crontab',
    # 'cust_auth',

    'mascat',
)

SECURE_SSL_REDIRECT = False
SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    # 'debug_toolbar.middleware.DebugToolbarMiddleware',
    # 'django.middleware.common.BrokenLinkEmailsMiddleware',
    'django.contrib.flatpages.middleware.FlatpageFallbackMiddleware',
    # 'myecommshop.SSLMiddleware.SSLRedirect',
    'myecommshop.timezoneMiddleware.TimezoneMiddleware',
    'myecommshop.XForwardedMiddleware.XForwardedForMiddleware',
    # 'ajaxtoolkit.middleware.AjaxMiddleware',
    # 'myecommshop.cat_menu_middleware.CatMenuMiddleware',
    # request object for models
    'myecommshop.request_for_model.RequestMiddleware',
    'simple_history.middleware.HistoryRequestMiddleware',
]

AUTHENTICATION_BACKENDS = (
    'myecommshop.backends.accounts.authentication.EmailOrMobilePhoneAsUsernameModelBackend',
    'django.contrib.auth.backends.ModelBackend'
)
ROOT_URLCONF = 'myecommshop.urls'
WSGI_APPLICATION = 'myecommshop.wsgi.application'
# Database
# https://docs.djangoproject.com/en/1.7/ref/settings/#databases
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': 'store_wyorg',
        'USER': 'store_wyorg',
        'PASSWORD': 'asdfasdf11',
        'HOST': '172.16.60.12',
        'PORT': '',
        'OPTIONS': {
            'sql_mode': 'TRADITIONAL',
            'charset': 'utf8',
            'isolation_level': 'read committed',
            'init_command': 'SET '
                            'character_set_connection=utf8,'
                            'collation_connection=utf8_general_ci',
            # 'storage_engine=INNODB,'
            # 'SESSION TRANSACTION ISOLATION LEVEL READ COMMITTED',
        }  # Now we have a mild degree of confidence :-)
    }
}


# DATABASES = {
#     'default': {
#         'ENGINE': 'django.db.backends.sqlite3',
#         'NAME': 'store.sqlite3',
#     }
# }


# Internationalization
# https://docs.djangoproject.com/en/1.7/topics/i18n/
LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_L10N = True
USE_TZ = True
# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/1.7/howto/static-files/
# STATIC_URL = '/static/'
SITE_NAME = 'wyorg'
META_KEYWORDS = ''
META_DESCRIPTION = ''

CURRENT_PATH = os.path.abspath(os.path.dirname(__file__))
TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [
            # insert your TEMPLATE_DIRS here
            os.path.join(CURRENT_PATH, 'templates_wyorg'),
        ],
        'OPTIONS': {
            'context_processors': [
                # Insert your TEMPLATE_CONTEXT_PROCESSORS here or use this
                # list if you haven't customized them:
                'myutils.context_processors.myecommshop',
                'django.contrib.auth.context_processors.auth',
                'django.template.context_processors.debug',
                'django.template.context_processors.i18n',
                'django.template.context_processors.media',
                'django.template.context_processors.static',
                'django.template.context_processors.tz',
                'django.contrib.messages.context_processors.messages',
                # 'django.core.context_processors.static',
                'zinnia.context_processors.version',  # Optional
            ],
            'loaders': [
                # insert your TEMPLATE_LOADERS here
                'django.template.loaders.filesystem.Loader',
                'django.template.loaders.app_directories.Loader',
                # ('django.template.loaders.cached.Loader', (
                #     'django.template.loaders.filesystem.Loader',
                #     'django.template.loaders.app_directories.Loader',
                # )),
            ],
            'libraries': {
                'site_helper_tags': 'myecommshop.templatetags.site_helper_tags',
            },
            'debug': DEBUG,
        },
    },
]

# is this required ??
WEBPACK_LOADER = {
    'APP': {
        'BUNDLE_DIR_NAME': 'bundles/',
        'STATS_FILE': os.path.join(BASE_DIR, 'webpack-stats.prod.json'),
    },
    'DEFAULT': {
        'BUNDLE_DIR_NAME': 'bundles/',
        'STATS_FILE': os.path.join(BASE_DIR, 'webpack-stats.prod.json'),
    }
}
REACT_APP_DIR = os.path.join(BASE_DIR)

STATIC_ROOT = '/home/ubuntu224/www/storepy3_wyorg/static/'
STATIC_URL = '/static/'
STATICFILES_DIRS = [
    '/home/ubuntu224/storepy3_wyorg/static_wyorg',
]

BUNDLE_PATH = os.path.join(STATIC_ROOT, 'static/dist/bundles/')
DEFAULT_CONFIG = 'DEFAULT'
STATICFILES_FINDERS = (
    'django.contrib.staticfiles.finders.FileSystemFinder',
    'django.contrib.staticfiles.finders.AppDirectoriesFinder',
    # 'django.contrib.staticfiles.finders.DefaultStorageFinder',
)
SITE_ID = 1
LOGIN_REDIRECT_URL = '/accounts/my_account/'
AUTH_PROFILE_MODULE = 'accounts.UserProfile'
# MEDIA_ROOT = os.path.join(CURRENT_PATH, 'static')
MEDIA_ROOT = '/home/ubuntu224/www/storepy3_wyorg/media/'
MEDIA_URL = '/media/'
PRODUCTS_PER_PAGE = 16
PRODUCTS_PER_ROW = 4
THUMBNAIL_DEBUG = True
NO_IMAGE_PLACEHOLDER_NAME_150x150 = '150x150&text=No Image Uploaded.gif'
NO_IMAGE_PLACEHOLDER_NAME_250x250 = '250x250&text=No Image Uploaded.gif'
NO_IMAGE_PLACEHOLDER_NAME_200x100 = '200x100-imagenotfound.png'

# CAPTCHA Configurations ************************************
# CAPTCHA_FONT_PATH = 'fonts/Vera.ttf'
CAPTCHA_FONT_SIZE = 36
CAPTCHA_IMAGE_SIZE = (200, 70)
CAPTCHA_LETTER_ROTATION = (-1, 1)
CAPTCHA_BACKGROUND_COLOR = '#c0c0c0'
CAPTCHA_FOREGROUND_COLOR = '#000'
CAPTCHA_CHALLENGE_FUNCT = 'captcha.helpers.random_char_challenge'
CAPTCHA_MATH_CHALLENGE_OPERATOR = '*'
CAPTCHA_NOISE_FUNCTIONS = (
    'captcha.helpers.noise_null',
)  # ('captcha.helpers.noise_arcs', 'captcha.helpers.noise_dots',)
CAPTCHA_FILTER_FUNCTIONS = ('captcha.helpers.post_smooth',)
# CAPTCHA_WORDS_DICTIONARY = '/usr/share/dict/words'
# To set audio  we need to install SOX and flite in server
# CAPTCHA_FLITE_PATH = os.environ.get('CAPTCHA_FLITE_PATH', None)
# CAPTCHA_SOX_PATH = os.environ.get('CAPTCHA_SOX_PATH', None)
CAPTCHA_TIMEOUT = 30
CAPTCHA_LENGTH = 6
CAPTCHA_DICTIONARY_MIN_LENGTH = 0
CAPTCHA_DICTIONARY_MAX_LENGTH = 99
CAPTCHA_OUTPUT_FORMAT = None  # u'%(image)s %(hidden_field)s %(text_field)s'

DOMAIN_PREFIX = "http://172.16.60.24:8004"

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': "[%(asctime)s] %(levelname)s [%(name)s:%(lineno)s] %(message)s",
            'datefmt': "%d/%b/%Y %H:%M:%S"
        },
        'simple': {
            'format': '%(levelname)s %(message)s'
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
        },
        'file': {
            'level': 'DEBUG',
            'class': 'logging.FileHandler',
            'filename': '/home/ubuntu224/logs/storepy3_wyorg/app.log',
            'formatter': 'verbose'
        },
        'mail_admins': {
            'level': 'ERROR',
            'class': 'django.utils.log.AdminEmailHandler',
        },
    },
    'loggers': {
        # 'django.db.backends' : {
        #     'handlers':['file'],
        #     'propagate': True,
        #     'level':'DEBUG',
        # },
        # 'django': {
        #     'handlers':['file'],
        #     'propagate': True,
        #     'level':'DEBUG',
        # },
        #
        '': {
            'handlers': ['file', 'console'],  # 'mail_admins'],
            'level': 'ERROR',
        },
    }
}
EMAIL_SUPERADMIN_USER = 'hemanthkumarc@gmail.com,'

# smtp setup *******************************
EMAIL_HOST = 'smtp.gmail.com'
EMAIL_HOST_USER = 'testchk17777@gmail.com'
EMAIL_HOST_PASSWORD = 'asdf17777'
EMAIL_PORT = 587
EMAIL_USE_TLS = True

# cripy forms **********
CRISPY_TEMPLATE_PACK = 'bootstrap3'

# currecy related ***********
CURRENCY_SYMBOL = u'₹'
DECIMAL_SEPARATOR = '.'
THOUSAND_SEPARATOR = ','
SITE_URL = "http://172.16.60.24:8004"

GEOIP_PATH = '/home/ubuntu224/storepy3_wyorg'

# payment gateway - payumoney ****
USE_TEST_PAYMENT_GATEWAY = True
PAYMENT_GATEWAY_PROD_URL = "https://secure.payu.in/_payment"
PROD_MERCHANT_ID = 0
PROD_MERCHANT_KEY = ""
PROD_MERCHANT_SALT = ""

PAYMENT_GATEWAY_TEST_URL = "https://test.payu.in/_payment"
TEST_MERCHANT_ID = 4936648
TEST_MERCHANT_KEY = "O2KhdusG"
TEST_MERCHANT_SALT = "Gp9v36CEI5"
HASH_SEQUENCE = "%(key)s|%(txnid)s|%(amount)s|%(productinfo)s|%(firstname)s|%(email)s|%(udf1)s|%(udf2)s|%(udf3)s|%(udf4)s|%(udf5)s|%(udf6)s|%(udf7)s|%(udf8)s|%(udf9)s|%(udf10)s|%(salt)s"
RETURN_HASH_SEQUENCE = "%(salt)s|%(status)s|%(udf10)s|%(udf9)s|%(udf8)s|%(udf7)s|%(udf6)s|%(udf5)s|%(udf4)s|%(udf3)s|%(udf2)s|%(udf1)s|%(email)s|%(firstname)s|%(productinfo)s|%(amount)s|%(txnid)s|%(key)s"
PAYMENT_GATEWAY_RETURN_SUCCESS_URL = "http://127.0.0.1/checkout/payment_gateway/complete"
PAYMENT_GATEWAY_RETURN_FAILURE_URL = "http://127.0.0.1/checkout/payment_gateway/failure"
PAYMENT_GATEWAY_RETURN_CANCEL_URL = "http://127.0.0.1/checkout/payment_gateway/cancel"
# PAYMENT_GATEWAY_RETURN_SUCCESS_URL = "http://www.wyorgstore.com/checkout/payment_gateway/complete"
# PAYMENT_GATEWAY_RETURN_FAILURE_URL = "http://www.wyorgstore.com/checkout/payment_gateway/failure"
# PAYMENT_GATEWAY_RETURN_CANCEL_URL = "http://www.wyorgstore.com/checkout/payment_gateway/cancel"

# *** Paytm payment gateway settings ***
HOST_URL = "https://wyorgstore.com"
PAYTM_MERCHANT_COMPANY_NAME = ""
PAYTM_CUSTOMER_ID = ""
PAYTM_INDUSTRY_TYPE_ID = "Retail"
PAYTM_CHANNEL_ID = "WEB"
PAYTM_MERCHANT_KEY = ""
PAYTM_MERCHANT_ID = ""
PAYTM_CALLBACK_URL = ""
PAYTM_WEBSITE = ""
PAYTM_TRANSACTION_STATUS_URL = "https://secure.paytm.in/oltp/HANDLER_INTERNAL/TXNSTATUS"
PAYTM_PAYMENT_GATEWAY_URL = "https://secure.paytm.com/oltp-web/processTransaction"

# msg91 *******************
MSG91_AUTHKEY = ""
MSG91_COUNTRY_IN = "91"
MSG91_SENDER = ""
MSG91_ROUTE = "4"
MSG91_OTP_AUTHKEY = ""
MSG91_OTP_SENDER = ""
# Message content to send. (For example : Your verification code is ##OTP##.)
MSG91_OTP_MESSAGE = "##OTP## is the One-Time Password(OTP). This OTP is valid for ##EXPIRY## minutes from the request."
MSG91_COUNTRY_IN_INTERNATIONAL_FORMAT = "+91"
MSG91_OTP_EXPIRY = "30"  # Expiry of OTP you can pass into minutes (default : 1440, max : 1440, min : 1)
MSG91_OTP_LENGTH = "6"  # Keep in between 4 to 9
MSG91_OTP_EMAIL_TEMPLATE = ""  # Email Template id

# EcomExpress **************
ECOMEXPRESS_ID = ''
ECOMEXPRESS_KEY = ''

# we have to either use memcache or redis *****

# CACHES = {
#     "default": {
#         "BACKEND": "django_redis.cache.RedisCache",
#         "LOCATION": "redis://127.0.0.1:6379/1",
#         # "LOCATION": "unix:/path/to/socket.sock?db=0",
#         # Different formats
#         # redis://[:password]@localhost:6379/0
#         # rediss://[:password]@localhost:6379/0
#         # unix://[:password]@/path/to/socket.sock?db=0
#         "OPTIONS": {
#             "CLIENT_CLASS": "django_redis.client.DefaultClient",
#             "PASSWORD": "<Redis!$99$/>",
#             # The latest available version of pickle is used by default. If you want set a concrete version,
#             # you can do it, using PICKLE_VERSION option:
#             "PICKLE_VERSION": -1,  # Use the latest protocol version
#             # Socket timeout can be set using SOCKET_TIMEOUT and SOCKET_CONNECT_TIMEOUT options:
#             "SOCKET_CONNECT_TIMEOUT": 5,  # in seconds
#             "SOCKET_TIMEOUT": 5,  # in seconds
#             # django_redis comes with compression support out of the box, but is deactivated by default. You can
#             # activate it setting up a concrete backend:
#             "COMPRESSOR": "django_redis.compressors.zlib.ZlibCompressor",
#             # lzma compression format:
#             # "COMPRESSOR": "django_redis.compressors.lzma.LzmaCompressor",
#             # Lz4 compression support (requires the lz4 library):
#             # "COMPRESSOR": "django_redis.compressors.lz4.Lz4Compressor",
#             # In some situations, when Redis is only used for cache, you do not want exceptions when Redis is down.
#             # This is default behavior in the memcached backend and it can be emulated in django-redis.
#             # "IGNORE_EXCEPTIONS": True,
#         }
#     }
# }
# When ignoring exceptions with IGNORE_EXCEPTIONS or DJANGO_REDIS_IGNORE_EXCEPTIONS, you may optionally log exceptions
# using the global variable DJANGO_REDIS_LOG_IGNORED_EXCEPTIONS in your settings file.
# DJANGO_REDIS_LOG_IGNORED_EXCEPTIONS = True
# Also, you can apply the same settings to all configured caches, you can set the global flag in your settings:
# DJANGO_REDIS_IGNORE_EXCEPTIONS = True
# Django can by default use any cache backend as session backend and you benefit from that by using django-redis
# as backend for session storage without installing any additional backends:

# SESSION_ENGINE = "django.contrib.sessions.backends.cache"
# SESSION_CACHE_ALIAS = "default"
# If you wish to specify the logger in which the exceptions are output,
# simply set the global variable DJANGO_REDIS_LOGGER to the string name and/or path of the desired logger.
# This will default to __name__ if no logger is specified and DJANGO_REDIS_LOG_IGNORED_EXCEPTIONS is True
# DJANGO_REDIS_LOGGER = 'some.specified.logger'
# [Region Redis End]
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.memcached.MemcachedCache',
        'LOCATION': '127.0.0.1:11211',
        'KEY_PREFIX': 'wyorg',
        # 'LOCATION': 'unix:/tmp/memcached.sock',
    }
}


ZINNIA_AUTO_MODERATE_COMMENTS = True
# WKHTMLTOPDF_CMD = '/home/ubuntu224/storepy3_wyorg/wkhtmltox/bin/wkhtmltopdf'
WKHTMLTOPDF_CMD = '/usr/local/bin/wkhtmltopdf'

REST_FRAMEWORK = {
    'COERCE_DECIMAL_TO_STRING': False,
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.TokenAuthentication',
    ],
    'EXCEPTION_HANDLER': 'myecommshop.drf_utils.custom_exception_handler',
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 25,
}
DEFAULT_FALLBACK_CITY = 'Bengaluru'

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
        'OPTIONS': {
            'min_length': 9,
        }
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]

SITEMAP_XML_PATH = '/home/ubuntu224/storepy3_wyorg/sitemap.xml'
ROBOTS_TXT_PATH = '/home/ubuntu224/storepy3_wyorg/robots.txt'
REST_SESSION_LOGIN = False


# securing solr *****************
SOLR_ADMIN = "admuser"
SOLR_ADMIN_PASS = "Z0yB6WmcbksNrv7jbsg2JFqiQ9jB4Rkf"

SOLR_USER = "admuser"
SOLR_PASS = "Z0yB6WmcbksNrv7jbsg2JFqiQ9jB4Rkf"


# solr ***********
HAYSTACK_CONNECTIONS = {
    'default': {
        'ENGINE': 'haystack.backends.solr_backend.SolrEngine',
        'URL': 'http://127.0.0.1:8983/solr/storepy3_wyorg',
        # ...or for multicore...
        # 'URL': 'http://127.0.0.1:8983/solr/mysite',
        'INCLUDE_SPELLING': True,
        # 'INDEX_NAME': 'haystack',
        # 'EXCLUDED_INDEXES': ['catalog.search_indexes.ProductIndex'],
    },
    # 'autocomplete': {
    #     'ENGINE': 'haystack.backends.solr_backend.SolrEngine',
    #     'URL': 'http://127.0.0.1:8983/solr/dmp_live',
    #     # ...or for multicore...
    #     # 'URL': 'http://127.0.0.1:8983/solr/mysite',
    #     'INCLUDE_SPELLING': True,
    #     'INDEX_NAME': 'autocomplete',
    #     'EXCLUDED_INDEXES': ['catalog.search_indexes.VendorProductIndex'],
    # }
}

CRONJOBS = [
    ('*/59 * * * *', 'myecommshop.cron.sync_summary_job', '>> /home/ubuntu224/logs/storepy3_wyorg/sync_summ.log'),
    ('*/59 * * * *', 'django.core.management.call_command', ['update_index'], {'--verbosity': 2},
     '>> /home/ubuntu224/logs/storepy3_wyorg/update_index.log')
    # ('0 0 * * *', 'myecommshop.cron.sync_summary_job', '>> /home/ubuntu224/storepy3_wyorg/logs/sync_summ.log'),
    # ('0 0 * * *', 'django.core.management.call_command', ['update_index'], {'--verbosity' : 2}, '>> /home/ubuntu224/storepy3_wyorg/logs/update_index.log')
]
PREPEND_WWW = False

# GMC ******************************************************
GMC_MERCHANT_ID = ""
GMC_WEBSITE_URL = "https://www.wyorgstore.com"
GMC_COUNTRY_CODE = "IN"
GOOGLE_SHOPPING_CLIENT_ID = "",
GOOGLE_SHOPPING_CLIENT_SECRET = "",
GOOGLE_SHOPPING_REFRESH_TOKEN = ""
GOOGLE_SHOPPING_ACCESS_TOKEN = "https://oauth2.googleapis.com/token",
GMC_CHANNEL = 'online'  # The products will be sold online.
GMC_CONTENT_LANGUAGE = 'en'  # The product details are provided in English.
GMC_TARGET_COUNTRY = 'IN'  # The products are sold in the USA.


CORS_ORIGIN_ALLOW_ALL = True
CORS_ORIGIN_WHITELIST = (
    'http://localhost:3000',
    'http://172.16.60.24:3000',
    'http://49.206.30.73:3000',
    'http://127.0.0.1:3000',
)

# currecy related ***********
CURRENCY_SYMBOL = u'₹'
# CURRENCY_SYMBOL = u'£'

DECIMAL_SEPARATOR = '.'
THOUSAND_SEPARATOR = ','


#----delivery opt--
ALLOW_CLICK_AND_COLLECT = False

#---platform commision---catalog(includes cat, prod, brand) , order
# COMM_STRATEGY = 'Catalog'
COMM_STRATEGY = 'Order'

# no. of decimal places in currency
DECIMAL_PLACES = 2

# country where ecomm is taking place
ECOMM_COUNTRY = 'IN'  # IN

# date time fmt **********
DATE_FMT = '%d/%m/%Y'
TIME_FMT = '%H:%M'  # 24 hrs
# TIME_FMT = '%I:%M %p' # 12 hrs
DATETIME_FMT = '%d/%m/%Y %H:%M'

USE_CACHE = True # False 

#--PAYPAL ---
PAYPAL_CURRENCY = "INR"
PAYPAL_RETURN_SUCCESS_URL = "http://127.0.0.1/checkout/payment_gateway/complete"
PAYPAL_RETURN_FAILURE_URL = "http://127.0.0.1/checkout/payment_gateway/failure"
PAYPAL_RETURN_CANCEL_URL = "http://127.0.0.1/checkout/payment_gateway/cancel"

PINCODE_VALIDATE = False
EMAIL_MANDATORY = False
USE_OTP = False
PRODUCT_UNIQUE = "PRODUCT"
USE_SHARED_CATALOG = True
SHOW_PRODUCT_IMAGE = False
USE_SVC_CODE = False
PAYMENT_METHODS = ['store_credit', 'cod']
USE_ONLY_STORE_CREDIT = False
DEFAULT_COD_CHARGES = 0

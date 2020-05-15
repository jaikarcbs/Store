#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Django settings for myecommshop project.

For more information on this file, see
https://docs.djangoproject.com/en/1.7/topics/settings/

For the full list of settings and their values, see
https://docs.djangoproject.com/en/1.7/ref/settings/
"""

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

ALLOWED_HOSTS = ['127.0.0.1', '142.93.213.44', ]

ADMINS = (('hemanth', 'hemanthkumarc@gmail.com'), ('testchk', 'testchk17777@gmail.com'))

MANAGERS = (('hemanth', 'hemanthkumarc@gmail.com'), )

EMAIL_SUBJECT_PREFIX = "[example-store.com] "

# Application definition

INSTALLED_APPS = (
    'dal',
    'dal_select2',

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
    'toastmessage',
    'haystack',

    'admin_dashboard',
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

    'dental_labs',
    'executive',

    'captcha',

    'webpack_loader',
    'django_crontab',
)

SECURE_SSL_REDIRECT = False
SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False

# MIDDLEWARE = [
#     'django.middleware.security.SecurityMiddleware',
#     'django.contrib.sessions.middleware.SessionMiddleware',
#     'django.middleware.common.CommonMiddleware',
#     'django.middleware.csrf.CsrfViewMiddleware',
#     'django.contrib.auth.middleware.AuthenticationMiddleware',
#     'django.contrib.messages.middleware.MessageMiddleware',
#     'django.middleware.clickjacking.XFrameOptionsMiddleware',
# ]

# MIDDLEWARE_CLASSES = (
MIDDLEWARE = [
    # 'debug_toolbar.middleware.DebugToolbarMiddleware',

    # 'django.middleware.common.BrokenLinkEmailsMiddleware',

    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.auth.middleware.SessionAuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',

    'django.contrib.flatpages.middleware.FlatpageFallbackMiddleware',

    # 'myecommshop.SSLMiddleware.SSLRedirect',
    'myecommshop.timezoneMiddleware.TimezoneMiddleware',
    'myecommshop.XForwardedMiddleware.XForwardedForMiddleware',
    # 'ajaxtoolkit.middleware.AjaxMiddleware',

    # request object for models
    'myecommshop.request_for_model.RequestMiddleware',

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
        'NAME': 'dmp_master',
        'USER': 'root',
        'PASSWORD': 'example-store',
        'HOST': '127.0.0.1',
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


SITE_NAME = 'example-store'
META_KEYWORDS = 'products'
META_DESCRIPTION = 'products'

# TEMPLATE_CONTEXT_PROCESSORS = (
#     'django.core.context_processors.auth',
#     'django.core.context_processors.debug',
#     'django.core.context_processors.i18n',
#     'django.core.context_processors.media',
#     'myutils.context_processors.myecommshop',
# )


# from django.conf import global_settings
# TEMPLATE_CONTEXT_PROCESSORS = global_settings.TEMPLATE_CONTEXT_PROCESSORS + [
#     'myutils.context_processors.myecommshop',
#     'django.core.context_processors.static',
#     # 'multiuploader.context_processors.booleans',
#     'django.contrib.auth.context_processors.auth',
#     'django.template.context_processors.i18n',
#     'django.template.context_processors.request',
#     'django.contrib.messages.context_processors.messages',
#     'zinnia.context_processors.version',  # Optional
# ]
# # CURRENT_PATH = os.path.abspath('.').decode('utf-8').replace('\\','/')
# CURRENT_PATH = os.path.abspath(os.path.dirname(__file__).decode('utf-8'))
# # List of callables that know how to import templates from various sources.
# TEMPLATE_LOADERS = (
#     'django.template.loaders.filesystem.Loader',
#     'django.template.loaders.app_directories.Loader',
#     #     'django.template.loaders.eggs.load_template_source',
# )
# TEMPLATE_DIRS = (
#     # Put strings here, like "/home/html/django_templates" or "C:/www/django/templates".
#     # Always use forward slashes, even on Windows.
#     # Don't forget to use absolute paths, not relative paths.
#     os.path.join(CURRENT_PATH, 'templates'),
# )


CURRENT_PATH = os.path.abspath(os.path.dirname(__file__).decode('utf-8'))
TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [
            # insert your TEMPLATE_DIRS here
            os.path.join(CURRENT_PATH, 'templates'),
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
                # 'django.template.loaders.filesystem.Loader',
                # 'django.template.loaders.app_directories.Loader',

                ('django.template.loaders.cached.Loader', (
                    'django.template.loaders.filesystem.Loader',
                    'django.template.loaders.app_directories.Loader',
                )),

            ],
            'libraries': {
                'site_helper_tags': 'myecommshop.templatetags.site_helper_tags',

            },
            'debug': DEBUG,
        },
    },
]

# TEMPLATE_DIRS = (
#     os.path.join(CURRENT_PATH, 'templates'),
# )

# WEBPACK_LOADER = {
#     'DEFAULT': {
#         'BUNDLE_DIR_NAME': 'bundles/',
#         'STATS_FILE': os.path.join(BASE_DIR, 'webpack-stats.json'),
#     }
# }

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

STATIC_ROOT = '/home/example-store/www/dmp/static/'

STATIC_URL = '/static/'

STATICFILES_DIRS = [
    '/home/example-store/dmp/static',
    os.path.join(STATIC_ROOT, 'dist'),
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
MEDIA_ROOT = '/home/example-store/www/dmp/media/'
MEDIA_URL = '/media/'

PRODUCTS_PER_PAGE = 16
PRODUCTS_PER_ROW = 4

THUMBNAIL_DEBUG = True

NO_IMAGE_PLACEHOLDER_NAME_150x150 = '150x150&text=No Image Uploaded.gif'
NO_IMAGE_PLACEHOLDER_NAME_250x250 = '250x250&text=No Image Uploaded.gif'
NO_IMAGE_PLACEHOLDER_NAME_200x100 = '200x100-imagenotfound.png'

# CAPTCHA Configurations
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

DOMAIN_PREFIX = "http://142.93.213.44"

# settings.py1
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
            'filename': '/home/example-store/dmp/mysite.log',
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

EMAIL_SUPERADMIN_USER = 'hemanthkumarc@gmail.com, testchk17777@gmail.com'

# smtp setup
EMAIL_HOST = 'mail.example-store.com'
EMAIL_HOST_USER = 'orders@example-store.com'
EMAIL_HOST_PASSWORD = 'ManMood12@#'
EMAIL_PORT = 587
EMAIL_USE_TLS = True

# EMAIL_HOST = 'smtp.gmail.com'
# EMAIL_HOST_USER = 'testchk17777@gmail.com'
# EMAIL_HOST_PASSWORD = 'asdf17777'
# EMAIL_PORT = 587
# EMAIL_USE_TLS = True


# cripy forms
# CRISPY_TEMPLATE_PACK = 'uni_form'
CRISPY_TEMPLATE_PACK = 'bootstrap3'

# currecy related
CURRENCY_SYMBOL = u'₹'

DECIMAL_SEPARATOR = '.'
THOUSAND_SEPARATOR = ','

SITE_URL = "http://142.93.213.44"
# SITE_URL = "http://142.93.213.44"

# DASHING = {
#     'REPOSITORY': 'https://cdn.rawgit.com/talpor/django-dashing-channel/master/repositories.json',
#     'INSTALLED_WIDGETS': ('number', 'list', 'graph',
#         'assignment',
#         'buildstatus',
#         'commitlist',
#         'fatlist',
#         'fatnumber',
#         'informednumber',
#         'linklist',
#         'sizednumber',
#         'skinnylist',
#         ),
#     'PERMISSION_CLASSES':  (
#         'dashing.permissions.IsAdminUser',
#     )
# }


GEOIP_PATH = '/home/example-store/geolite2'

# MULTIUPLOADER_FILES_FOLDER = '/home/example-store/dmp_newtheme2/media/multiuploader' #- media location where to store files
# MULTIUPLOADER_FILE_EXPIRATION_TIME = 3600 #- time, when the file is expired (and it can be cleaned with clean_files command).
# MULTIUPLOADER_FORMS_SETTINGS = {
#     'default': {
#         'FILE_TYPES' : ["txt","zip","jpg","jpeg","flv","png"],
#         'CONTENT_TYPES' : [
#                 'image/jpeg',
#                 'image/png',
#                 'application/msword',
#                 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
#                 'application/vnd.ms-excel',
#                 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
#                 'application/vnd.ms-powerpoint',
#                 'application/vnd.openxmlformats-officedocument.presentationml.presentation',
#                 'application/vnd.oasis.opendocument.text',
#                 'application/vnd.oasis.opendocument.spreadsheet',
#                 'application/vnd.oasis.opendocument.presentation',
#                 'text/plain',
#                 'text/rtf',
#                     ],
#         'MAX_FILE_SIZE': 10485760,
#         'MAX_FILE_NUMBER':5,
#         'AUTO_UPLOAD': True,
#         },
#     'images':{
#         'FILE_TYPES' : ['jpg', 'jpeg', 'png', 'gif', 'svg', 'bmp', 'tiff', 'ico' ],
#         'CONTENT_TYPES' : [
#             'image/gif',
#             'image/jpeg',
#             'image/pjpeg',
#             'image/png',
#             'image/svg+xml',
#             'image/tiff',
#             'image/vnd.microsoft.icon',
#             'image/vnd.wap.wbmp',
#             ],
#         'MAX_FILE_SIZE': 10485760,
#         'MAX_FILE_NUMBER':5,
#         'AUTO_UPLOAD': True,
#         },
#     # 'video':{
#     #     'FILE_TYPES' : ['flv', 'mpg', 'mpeg', 'mp4' ,'avi', 'mkv', 'ogg', 'wmv', 'mov', 'webm' ],
#     #     'CONTENT_TYPES' : [
#     #         'video/mpeg',
#     #         'video/mp4',
#     #         'video/ogg',
#     #         'video/quicktime',
#     #         'video/webm',
#     #         'video/x-ms-wmv',
#     #         'video/x-flv',
#     #         ],
#     #     'MAX_FILE_SIZE': 10485760,
#     #     'MAX_FILE_NUMBER':5,
#     #     'AUTO_UPLOAD': True,
#     # },
#     # 'audio':{
#     #     'FILE_TYPES' : ['mp3', 'mp4', 'ogg', 'wma', 'wax', 'wav', 'webm' ],
#     #     'CONTENT_TYPES' : [
#     #         'audio/basic',
#     #         'audio/L24',
#     #         'audio/mp4',
#     #         'audio/mpeg',
#     #         'audio/ogg',
#     #         'audio/vorbis',
#     #         'audio/x-ms-wma',
#     #         'audio/x-ms-wax',
#     #         'audio/vnd.rn-realaudio',
#     #         'audio/vnd.wave',
#     #         'audio/webm'
#     #         ],
#     #     'MAX_FILE_SIZE': 10485760,
#     #     'MAX_FILE_NUMBER':5,
#     #     'AUTO_UPLOAD': True,
#     # }

#     }


# settings related to payment gateway - payumoney ****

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

PAYMENT_GATEWAY_RETURN_SUCCESS_URL = "http://142.93.213.44/checkout/payment_gateway/complete"
PAYMENT_GATEWAY_RETURN_FAILURE_URL = "http://142.93.213.44/checkout/payment_gateway/failure"
PAYMENT_GATEWAY_RETURN_CANCEL_URL = "http://142.93.213.44/checkout/payment_gateway/cancel"

# PAYMENT_GATEWAY_RETURN_SUCCESS_URL = "http://www.example-store.com/checkout/payment_gateway/complete"
# PAYMENT_GATEWAY_RETURN_FAILURE_URL = "http://www.example-store.com/checkout/payment_gateway/failure"
# PAYMENT_GATEWAY_RETURN_CANCEL_URL = "http://www.example-store.com/checkout/payment_gateway/cancel"

# *** Paytm payment gateway settings ***
HOST_URL = "https://example-store.com"
PAYTM_MERCHANT_COMPANY_NAME = "Example Store"
PAYTM_CUSTOMER_ID = ""
PAYTM_INDUSTRY_TYPE_ID = "Retail"
PAYTM_CHANNEL_ID = "WEB"

PAYTM_MERCHANT_KEY = ""
PAYTM_MERCHANT_ID = ""
PAYTM_CALLBACK_URL = ""
PAYTM_WEBSITE = ""
PAYTM_TRANSACTION_STATUS_URL = "https://secure.paytm.in/oltp/HANDLER_INTERNAL/TXNSTATUS"
PAYTM_PAYMENT_GATEWAY_URL = "https://secure.paytm.com/oltp-web/processTransaction"

# msg91
MSG91_AUTHKEY = "185994AeTdKrODqUO5af04862"
MSG91_COUNTRY_IN = "91"
MSG91_SENDER = "DealIN"
MSG91_ROUTE = "4"
MSG91_OTP_AUTHKEY = "185994A90xHZ0V05af04862"
MSG91_OTP_SENDER = "D32OTP"
# Message content to send. (For example : Your verification code is ##OTP##.)
MSG91_OTP_MESSAGE = "##OTP## is the One-Time Password(OTP). This OTP is valid for ##EXPIRY## minutes from the request."
MSG91_COUNTRY_IN_INTERNATIONAL_FORMAT = "+91"
MSG91_OTP_EXPIRY = "30"  # Expiry of OTP you can pass into minutes (default : 1440, max : 1440, min : 1)
MSG91_OTP_LENGTH = "6"  # Keep in between 4 to 9
MSG91_OTP_EMAIL_TEMPLATE = "566"  # Email Template id

# EcomExpress
ECOMEXPRESS_ID = ''
ECOMEXPRESS_KEY = ''

CACHES = {
    "default": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": "redis://127.0.0.1:6379/1",
        # "LOCATION": "unix:/path/to/socket.sock?db=0",
        # Different formats
        # redis://[:password]@localhost:6379/0
        # rediss://[:password]@localhost:6379/0
        # unix://[:password]@/path/to/socket.sock?db=0
        "OPTIONS": {
            "CLIENT_CLASS": "django_redis.client.DefaultClient",
            "PASSWORD": "<Redis!$99$/>",

            # The latest available version of pickle is used by default. If you want set a concrete version,
            # you can do it, using PICKLE_VERSION option:
            "PICKLE_VERSION": -1,  # Use the latest protocol version
            # Socket timeout can be set using SOCKET_TIMEOUT and SOCKET_CONNECT_TIMEOUT options:
            "SOCKET_CONNECT_TIMEOUT": 5,  # in seconds
            "SOCKET_TIMEOUT": 5,  # in seconds

            # django_redis comes with compression support out of the box, but is deactivated by default. You can
            # activate it setting up a concrete backend:
            "COMPRESSOR": "django_redis.compressors.zlib.ZlibCompressor",

            # lzma compression format:
            # "COMPRESSOR": "django_redis.compressors.lzma.LzmaCompressor",

            # Lz4 compression support (requires the lz4 library):
            # "COMPRESSOR": "django_redis.compressors.lz4.Lz4Compressor",

            # In some situations, when Redis is only used for cache, you do not want exceptions when Redis is down.
            # This is default behavior in the memcached backend and it can be emulated in django-redis.
            # "IGNORE_EXCEPTIONS": True,
        }
    }
}
# When ignoring exceptions with IGNORE_EXCEPTIONS or DJANGO_REDIS_IGNORE_EXCEPTIONS, you may optionally log exceptions
# using the global variable DJANGO_REDIS_LOG_IGNORED_EXCEPTIONS in your settings file.
# DJANGO_REDIS_LOG_IGNORED_EXCEPTIONS = True
# Also, you can apply the same settings to all configured caches, you can set the global flag in your settings:
# DJANGO_REDIS_IGNORE_EXCEPTIONS = True
# Django can by default use any cache backend as session backend and you benefit from that by using django-redis
# as backend for session storage without installing any additional backends:
SESSION_ENGINE = "django.contrib.sessions.backends.cache"
SESSION_CACHE_ALIAS = "default"
# If you wish to specify the logger in which the exceptions are output,
# simply set the global variable DJANGO_REDIS_LOGGER to the string name and/or path of the desired logger.
# This will default to __name__ if no logger is specified and DJANGO_REDIS_LOG_IGNORED_EXCEPTIONS is True
# DJANGO_REDIS_LOGGER = 'some.specified.logger'

# [Region Redis End]

# CACHES = {
#     'default': {
#         'BACKEND': 'django.core.cache.backends.memcached.MemcachedCache',
#         # 'LOCATION': '127.0.0.1:11211',
#         'LOCATION': 'unix:/tmp/memcached.sock',
#     }
# }

ZINNIA_AUTO_MODERATE_COMMENTS = True

# WKHTMLTOPDF_CMD = '/home/example-store/wkhtmltox/bin/wkhtmltopdf'
WKHTMLTOPDF_CMD = '/usr/local/bin/wkhtmltopdf'

REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.TokenAuthentication',
    ],

}

DEFAULT_FALLBACK_CITY = 'Bengaluru'

# AUTH_PASSWORD_VALIDATORS = [
#     {
#         'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
#     },
#     {
#         'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
#         'OPTIONS': {
#             'min_length': 9,
#         }
#     },
#     {
#         'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
#     },
#     {
#         'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
#     },
# ]

SITEMAP_XML_PATH = '/home/example-store/dmp/sitemap.xml'
ROBOTS_TXT_PATH = '/home/example-store/dmp/robots.txt'

REST_SESSION_LOGIN = False

HAYSTACK_CONNECTIONS = {
    'default': {
        'ENGINE': 'haystack.backends.solr_backend.SolrEngine',
        'URL': 'http://127.0.0.1:8983/solr/dmp_live',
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
    ('*/59 * * * *', 'myecommshop.cron.sync_summary_job', '>> /home/example-store/logs/sync_summ.log'),
    ('*/59 * * * *', 'django.core.management.call_command', ['update_index'], {'--verbosity': 2},
     '>> /home/example-store/logs/update_index.log')
    # ('0 0 * * *', 'myecommshop.cron.sync_summary_job', '>> /home/example-store/logs/sync_summ.log'),
    # ('0 0 * * *', 'django.core.management.call_command', ['update_index'], {'--verbosity' : 2}, '>> /home/example-store/logs/update_index.log')

]
PREPEND_WWW = False

#settings related to GMC
GMC_MERCHANT_ID = "114456553"
GMC_WEBSITE_URL = "https://www.example-store.com"
GMC_COUNTRY_CODE = "IN"

GOOGLE_SHOPPING_CLIENT_ID="271045804638-pce22n576bmlhnaemuit6djfdn5si02k.apps.googleusercontent.com",
GOOGLE_SHOPPING_CLIENT_SECRET="cGacjGPxIcCbfeKubKElo8Re",
GOOGLE_SHOPPING_REFRESH_TOKEN="1//0gwOWfIvn90vSCgYIARAAGBASNwF-L9Ir4XL3nFd-1jRVRiVn003HelWRtpjCWJjIuB9L0uS9kUjlAGp16uPyPyQUgAD0eh_EDH0"
GOOGLE_SHOPPING_ACCESS_TOKEN = "https://oauth2.googleapis.com/token",

# The products will be sold online.
GMC_CHANNEL = 'online'
# The product details are provided in English.
GMC_CONTENT_LANGUAGE = 'en'
# The products are sold in the USA.
GMC_TARGET_COUNTRY = 'IN'

SOLR_USER = 'gnanikumar'
SOLR_PASS = 'plm11plm'

SOLR_ADMIN = "dental"
SOLR_ADMIN_PASS = "ManMood12@#"

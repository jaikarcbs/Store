import datetime

from django.urls import reverse
from lxml import etree, objectify

from catalog.models import VendorProduct, Vendor, Brand
from facetednav.models import CategorySummary, ProductAttributeSummary
from myecommshop import settings
from myecommshop.settings import DOMAIN_PREFIX
import logging
logger = logging.getLogger(__name__)

# from xml.etree.ElementTree import Element, SubElement, Comment, tostring


def create_url(data):
    """
    Create an appointment XML element
    """
    url = objectify.Element("url")
    url.loc = "%s%s" % (DOMAIN_PREFIX, data["loc"])
    url.lastmod = data["lastmod"]
    url.changefreq = data["changefreq"]
    url.priority = data["priority"]
    return url


def run():
    # <?xml version="1.0" encoding="UTF-8"?>
    # <urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
    #    <url>
    #       <loc>http://www.example.com/</loc>
    #       <lastmod>2005-01-01</lastmod>
    #       <changefreq>monthly</changefreq>
    #       <priority>0.8</priority>
    #    </url>
    # </urlset>
    """
    Create an XML file
    """

    try:




      xml = '''<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
      </urlset>
      '''

      root = objectify.fromstring(xml)

      site_url = create_url({"loc": "/",
                             "lastmod": datetime.datetime.today().strftime('%Y-%m-%d'),
                             "changefreq": "daily",
                             "priority": 0.5,
                             })
      root.append(site_url)

      url = "/about_us/"
      site_url = create_url({"loc": url,
                             "lastmod": datetime.datetime.today().strftime('%Y-%m-%d'),
                             "changefreq": "daily",
                             "priority": 0.5,
                             })
      root.append(site_url)

      url = "/accounts/login/"
      site_url = create_url({"loc": url,
                             "lastmod": datetime.datetime.today().strftime('%Y-%m-%d'),
                             "changefreq": "daily",
                             "priority": 0.5,
                             })
      root.append(site_url)

      # url = "/accounts/logout/"
      # site_url = create_url({"loc": url,
      #                        "lastmod": datetime.datetime.today().strftime('%Y-%m-%d'),
      #                        "changefreq": "daily",
      #                        "priority": 0.5,
      #                        })
      # root.append(site_url)

      url = "/accounts/register/"
      site_url = create_url({"loc": url,
                             "lastmod": datetime.datetime.today().strftime('%Y-%m-%d'),
                             "changefreq": "daily",
                             "priority": 0.5,
                             })
      root.append(site_url)

      # url = "/weblog/"
      # site_url = create_url({"loc": url,
      #                        "lastmod": datetime.datetime.today().strftime('%Y-%m-%d'),
      #                        "changefreq": "daily",
      #                        "priority": 0.5,
      #                        })
      # root.append(site_url)

      vp_qs = VendorProduct.objects.filter(vendor__status='approved').select_related('product').prefetch_related('vendor')
      for vp in vp_qs:
          url = "%s?vendor_slug=%s" % (reverse('catalog_product', args=[ vp.product.slug]),  vp.vendor.slug)
          #url = "%s?vendor_slug=%s"%(reverse('catalog_product', kwargs={'product_slug': vp.product.slug,'vendor_slug': vp.vendor.slug})
          site_url = create_url({"loc": url,
                                 "lastmod": datetime.datetime.today().strftime('%Y-%m-%d'),
                                 "changefreq": "daily",
                                 "priority": 0.5,
                                 })
          root.append(site_url)

      cat_summs = CategorySummary.objects.filter(product_count__gt=0, vendor__status='approved') \
          .values_list('category_slug', flat=True)

      # print cat_summs

      cat_summs = list(set(cat_summs))
      # print cat_summs

      # cat_qs = Category.objects.all()
      # for cat in cat_qs:
      for cat_slug in cat_summs:
          # print reverse('browse_site_catalog', kwargs={'category_slug': cat_slug})
          url = reverse('browse_site_category_catalog_land', kwargs={'category_slug': cat_slug})
          site_url = create_url({"loc": url,
                                 "lastmod": datetime.datetime.today().strftime('%Y-%m-%d'),
                                 "changefreq": "daily",
                                 "priority": 0.5,
                                 })
          root.append(site_url)

      v_qs = Vendor.objects.filter(status='approved')
      for v in v_qs:
          # print reverse('vendor_catalog', kwargs={'vendor_slug': v.slug})
          url = reverse('vendor_catalog', kwargs={'vendor_slug': v.slug})
          site_url = create_url({"loc": url,
                                 "lastmod": datetime.datetime.today().strftime('%Y-%m-%d'),
                                 "changefreq": "daily",
                                 "priority": 0.5,
                                 })
          root.append(site_url)

      # cat_summs = CategorySummary.objects.filter(product_count__gt=0, vendor__status='approved').values('category_slug')

      brand_slugs = ProductAttributeSummary.objects.filter(attribute_slug='product_manufacturer',
                                                           product_count__gt=0, vendor__status='approved').values_list(
          'attribute_value_slug', flat=True)

      # brand_qs = Brand.objects.filter(slug__in=brand_slugs)
      if settings.ECOMM_COUNTRY == "UK":
          brand_qs = Brand.objects.filter(vendor__status='approved')
      else:
        brand_qs = Brand.objects.filter(slug__in=brand_slugs)
          # brand_qs = Brand.objects.all

      for brand in brand_qs:
          # print reverse('browse_site_catalog', kwargs={'brand_slug': brand.slug})
          url = reverse('browse_site_brand_catalog_land', kwargs={'brand_slug': brand.slug})
          site_url = create_url({"loc": url,
                                 "lastmod": datetime.datetime.today().strftime('%Y-%m-%d'),
                                 "changefreq": "daily",
                                 "priority": 0.5,
                                 })
          root.append(site_url)

          # brand_cat_qs = brand.categories.all()
          # for brand_cat in brand_cat_qs:
          #     # print reverse('browse_site_catalog', kwargs={'brand_slug': brand.slug, 'category_slug': brand_cat.slug})
          #     url2 = reverse('browse_site_category_brand_catalog',
          #                    kwargs={'brand_slug': brand.slug, 'category_slug': brand_cat.slug})
          #     site_url = create_url({"loc": url2,
          #                            "lastmod": datetime.datetime.today().strftime('%Y-%m-%d'),
          #                            "changefreq": "daily",
          #                            "priority": 0.5,
          #                            })
          #     root.append(site_url)

      # vendor brands and categories *********
      # vendor_dict = dict([(v.id, v.slug) for v in v_qs])

      # cat_summs = CategorySummary.objects.filter(product_count__gt=0, vendor__status='approved') \
      #     .values_list('category_slug', 'vendor')
      # print cat_summs

      # for cat_slug, v_id in cat_summs:
      #     # print reverse('vendor_category_catalog', kwargs={'vendor_slug': vendor_dict.get(v_id, None), 'category_slug': cat_slug})
      #     url = reverse('vendor_category_catalog',
      #                   kwargs={'vendor_slug': vendor_dict.get(v_id, None), 'category_slug': cat_slug})
      #     site_url = create_url({"loc": url,
      #                            "lastmod": datetime.datetime.today().strftime('%Y-%m-%d'),
      #                            "changefreq": "daily",
      #                            "priority": 0.5,
      #                            })
      #     root.append(site_url)

      # attr_summs = ProductAttributeSummary.objects.filter(attribute_slug='product_manufacturer',
      #                                                     product_count__gt=0, vendor__status='approved').values_list(
      #     'vendor', 'attribute_value_slug')
      # # print attr_summs

      # # brand_slugs = [brand_slug for v_id, brand_slug in attr_summs]
      # # brand_qs = Brand.objects.filter(slug__in=brand_slugs)
      # # for brand in brand_qs:

      # for v_id, brand_slug in attr_summs:
      #     # print reverse('vendor_brand_catalog', kwargs={'brand_slug': brand_slug, 'vendor_slug': vendor_dict.get(v_id, None), })
      #     url = reverse('vendor_brand_catalog',
      #                   kwargs={'brand_slug': brand_slug, 'vendor_slug': vendor_dict.get(v_id, None), })
      #     site_url = create_url({"loc": url,
      #                            "lastmod": datetime.datetime.today().strftime('%Y-%m-%d'),
      #                            "changefreq": "daily",
      #                            "priority": 0.5,
      #                            })
      #     root.append(site_url)

      #     try:
      #         brand = Brand.objects.get(slug=brand_slug)

      #         brand_cat_qs = brand.categories.all()
      #         for brand_cat in brand_cat_qs:
      #             # print reverse('vendor_category_brand_catalog', kwargs={'brand_slug': brand.slug, 'category_slug': brand_cat.slug, 'vendor_slug': vendor_dict.get(v_id, None), })
      #             url2 = reverse('vendor_category_brand_catalog',
      #                            kwargs={'brand_slug': brand.slug, 'category_slug': brand_cat.slug,
      #                                    'vendor_slug': vendor_dict.get(v_id, None), })
      #             site_url = create_url({"loc": url2,
      #                                    "lastmod": datetime.datetime.today().strftime('%Y-%m-%d'),
      #                                    "changefreq": "daily",
      #                                    "priority": 0.5,
      #                                    })
      #             root.append(site_url)
      #     except Exception as e:
      #         pass

      #     'vendor_category_catalog'
      # 'vendor_category_brand_catalog'
      # 'vendor_brand_catalog'

      # remove lxml annotation
      objectify.deannotate(root)
      etree.cleanup_namespaces(root)

      # # create the xml string
      obj_xml = etree.tostring(root,
                               pretty_print=True,
                               xml_declaration=True, encoding="utf-8", with_tail=True)
      # print obj_xml

      try:
          print('sitemap.xml')
          with open("sitemap.xml", "wb") as xml_writer:
              xml_writer.write(obj_xml)
      except IOError:
          pass

    except Exception as e:
      print(e)
      # raise e
      logger.exception("Error while generating sitemap.",e)

# ----------------------------------------------------------------------
# from python shell
# >>> import os
# >>> os.environ['DJANGO_SETTINGS_MODULE'] = 'myecommshop.settings'
# >>> import django
# >>> django.setup()
# >>> from scripts import sitemap_gen
# >>> sitemap_gen.run()

# commandline or terminal
# python manage.py runscript sitemap_gen

if __name__ == "__main__":
    # create_xml()
    # generate_sitemap()
    run()

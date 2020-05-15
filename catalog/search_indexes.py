import collections

from django.utils.text import slugify
from haystack import indexes

from .models import VendorProduct, ProductAttribute, IntraStateTax, ProductStockSummary, ProductReviewSummary


class VendorProductIndex(indexes.SearchIndex, indexes.Indexable):
    text = indexes.CharField(document=True, use_template=True)
    product_id = indexes.IntegerField(model_attr='product_id', indexed=False)
    vendor_product_id = indexes.IntegerField(model_attr='id', indexed=False)

    # We add this for autocomplete.
    product_title_auto = indexes.EdgeNgramField(model_attr='product__title')
    product_title = indexes.CharField(model_attr='product__title')
    product_slug = indexes.CharField(model_attr='product__slug', indexed=False)
    vendor_id = indexes.IntegerField(model_attr='vendor_id', indexed=False)
    vendor = indexes.CharField(model_attr='vendor__title', faceted=True)
    vendor_slug = indexes.CharField(model_attr='vendor__slug', indexed=False)
    vendor_status = indexes.CharField(model_attr='vendor__status', indexed=False)
    product_manufacturer = indexes.CharField(model_attr='product__manufacturer', null=True)
    product_brand = indexes.CharField(model_attr='product__brand_info', null=True, faceted=True)
    product_brand_id = indexes.IntegerField(model_attr='product__brand_info_id', null=True, indexed=False)
    product_description = indexes.CharField(model_attr='product__description', null=True)
    product_detail_description = indexes.CharField(model_attr='product__detail_description', null=True)
    product_meta_keywords = indexes.CharField(model_attr='product__meta_keywords', null=True)
    product_meta_description = indexes.CharField(model_attr='product__meta_description', null=True)

    product_categories = indexes.MultiValueField(model_attr='product__categories__name', faceted=True)
    product_categories_ids = indexes.MultiValueField(model_attr='product__categories__id', faceted=False, indexed=False)
    product_attributes = indexes.MultiValueField(faceted=True, model_attr='get_product_attributes')

    product_sku = indexes.CharField(model_attr='product__sku', null=True)
    product_hsn_code = indexes.CharField(model_attr='product__hsn_code__title', null=True)
    sku = indexes.CharField(model_attr='sku', null=True, indexed=False)
    weight_in_grams = indexes.DecimalField(model_attr='product__weight_in_grams', indexed=False)

    product_is_active = indexes.BooleanField(model_attr='product__is_active', indexed=False)
    vp_is_active = indexes.BooleanField(model_attr='is_active', indexed=False)
    product_is_base_product = indexes.BooleanField(model_attr='product__is_base_product', indexed=False)
    product_is_a_product_variant = indexes.BooleanField(model_attr='product__is_a_product_variant', indexed=False)

    product_created = indexes.DateTimeField(model_attr='product__created', indexed=False)
    product_modified = indexes.DateTimeField(model_attr='product__modified', indexed=False)
    vp_product_created = indexes.DateTimeField(model_attr='created', indexed=False)
    vp_product_modified = indexes.DateTimeField(model_attr='modified', indexed=False)

    instock = indexes.BooleanField(default=True)
    price = indexes.DecimalField(model_attr='price_incl_tax', faceted=True)
    price_excl_tax = indexes.DecimalField(model_attr='price_excl_tax', faceted=False, indexed=False)
    price_incl_tax = indexes.DecimalField(model_attr='price_incl_tax', faceted=False, indexed=False)
    discount_percent = indexes.DecimalField(model_attr='discount_percent', faceted=True)

    # Rating and number of users
    vp_rating = indexes.DecimalField(default=0.0)
    vp_number_of_users = indexes.IntegerField(default=0)

    ranking = indexes.DecimalField(model_attr='ranking', indexed=False)
    vendor_page_rank = indexes.DecimalField(model_attr='vendor_page_rank', indexed=False)
    cat_page_rank = indexes.DecimalField(model_attr='cat_page_rank', indexed=False)
    brand_page_rank = indexes.DecimalField(model_attr='brand_page_rank', indexed=False)
    home_cat_page_rank = indexes.DecimalField(model_attr='home_cat_page_rank', indexed=False)
    home_brand_page_rank = indexes.DecimalField(model_attr='home_brand_page_rank', indexed=False)

    popularity = indexes.FloatField(default=0.0)

    is_bestseller = indexes.BooleanField(model_attr='product__is_bestseller', indexed=False)
    is_featured = indexes.BooleanField(model_attr='product__is_featured', indexed=False)
    cod_not_applicable = indexes.BooleanField(model_attr='product__cod_not_applicable', indexed=False)
    visible_to_custom_cat = indexes.BooleanField(model_attr='visible_to_custom_cat', indexed=False)

    url = indexes.CharField(model_attr='get_absolute_url', null=True, indexed=False)

    product_technical_sheet_filepath = indexes.CharField(model_attr='product__technical_sheet_filepath', null=True,
                                                         indexed=False)
    product_brochure_url = indexes.CharField(model_attr='product__brochure_url', null=True, indexed=False)
    product_directions_for_use_url = indexes.CharField(model_attr='product__directions_for_use_url', null=True,
                                                       indexed=False)

    image = indexes.CharField(model_attr='product__image', null=True, indexed=False)
    image2 = indexes.CharField(model_attr='product__image2', null=True, indexed=False)
    image3 = indexes.CharField(model_attr='product__image3', null=True, indexed=False)
    image4 = indexes.CharField(model_attr='product__image4', null=True, indexed=False)
    image_thumbnail = indexes.CharField(model_attr='product__image_thumbnail', null=True, indexed=False)
    image_thumbnail2 = indexes.CharField(model_attr='product__image_thumbnail2', null=True, indexed=False)
    image_thumbnail3 = indexes.CharField(model_attr='product__image_thumbnail3', null=True, indexed=False)
    image_thumbnail4 = indexes.CharField(model_attr='product__image_thumbnail4', null=True, indexed=False)

    image_caption = indexes.CharField(model_attr='product__image_caption', null=True, indexed=False)

    def __init__(self, *args, **kwargs):
        super(VendorProductIndex, self).__init__(*args, **kwargs)

        self.prod_attr_dict = collections.defaultdict(list)
        prod_attrs = ProductAttribute.objects.all().select_related('product').select_related('attribute')
        for t in prod_attrs:
            self.prod_attr_dict[t.product_id].append(t)

        self.prod_tax_dict = collections.defaultdict(list)
        intra_state_taxes = IntraStateTax.objects.all().select_related('tax_class')
        for t in intra_state_taxes:
            self.prod_tax_dict[t.product_id].append(t.tax_class)

    def get_model(self):
        return VendorProduct

    def index_queryset(self, using=None):
        """Used when the entire index for model is updated."""
        vps = self.get_model().objects.select_related('vendor').select_related('product').filter(
            vendor__status='approved', price_incl_tax__gt=0, is_active=True,
            product__is_base_product=False).prefetch_related('product__categories').prefetch_related(
            'product__attributes')
        return vps

    def prepare(self, obj):
        prepared_data = super(VendorProductIndex, self).prepare(obj)
        if obj:
            stock_qs = ProductStockSummary.objects.filter(vendor_product_id=obj.id)
            if stock_qs:
                if stock_qs.first().quantity < 1:
                    prepared_data['instock'] = False
            else:
                prepared_data['instock'] = False

            review_summary = ProductReviewSummary.objects.filter(vendor_product_id=obj.id)
            if review_summary:
                if review_summary.count() > 0:
                    prepared_data['vp_rating'] = review_summary.first().rating
                    prepared_data['vp_number_of_users'] = review_summary.first().number_of_users
        return prepared_data

    def prepare_product_attributes(self, obj):
        p_attrs = self.prod_attr_dict.get(obj.product_id)
        if p_attrs:
            attrs = ["%s_%s" % (a.attribute.slug, slugify(a.value)) for a in p_attrs]
            return attrs
        else:
            return []

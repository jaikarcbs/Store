# this method is for get model if any conflicts rise error
def get_model(app_name, model_name):
    """
    :param app_name: apps in project
    :param model_name: db model class names
    :return: db model
    This method returns None if the model does't exist in any specified app or in any models,
    you need to check if returned model or None
    """

    app_name = str(app_name).lower()
    model_name = str(model_name).lower()

    # define application here, name exact name of application in lower case
    ACCOUNTS = 'accounts'
    ADMIN_DASHBOARD = 'admin_dashboard'
    BANNER = 'banner'
    CART = 'cart'
    CATALOG = 'catalog'
    CHECKOUT = 'checkout'
    COMPANY = 'company'
    COUPON = 'coupon'
    CUSTOMERCREDIT = 'customercredit'
    DASHBOARD = 'dashboard'
    EMAILTEMPLATE = 'emailtemplate'
    EXECUTIVE = 'executive'

    APPS_MODELS_DICT = {
        ACCOUNTS: {},
        ADMIN_DASHBOARD: {},
        BANNER: {},
        CART: {},
        CATALOG: {},
        CHECKOUT: {},
        COMPANY: {},
        COUPON: {},
        CUSTOMERCREDIT: {},
        DASHBOARD: {},
        EMAILTEMPLATE: {},
        EXECUTIVE: get_executive_models(),
    }

    if APPS_MODELS_DICT.get(app_name, None):
        return APPS_MODELS_DICT.get(app_name).get(model_name, None)

    return None


def get_executive_models():
    from executive.models import Executive, ExecutiveCustomer, Payment, CommissionSlab, CommissionSlabApplicableItem, \
        ExecutiveCollectedOffer, CommissionAgainstOrder, PaymentLine, Resource, OfferBanner, BannerItem
    models_dict = {
        'executive': Executive,
        'executivecustomer': ExecutiveCustomer,
        'payment': Payment,
        'commissionslab': CommissionSlab,
        'commissionslabapplicableitem': CommissionSlabApplicableItem,
        'executivecollectedoffer': ExecutiveCollectedOffer,
        'commissionagainstorder': CommissionAgainstOrder,
        'paymentline': PaymentLine,
        'resource': Resource,
        'offerbanner': OfferBanner,
        'banneritem': BannerItem
    }

    return models_dict

# implement function here for application models and call the function in get_model()

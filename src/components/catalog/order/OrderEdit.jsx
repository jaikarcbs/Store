import React, {Component} from 'react';
import 'babel-polyfill'
import {connect} from 'react-redux';
import {withStyles} from '@material-ui/core/styles';
import {orders, auth} from "../../../actions/index";
import {change, getFormValues, reduxForm} from "redux-form";
import PropTypes from 'prop-types';
import Tabs from '@material-ui/core/Tabs';
import Tab from '@material-ui/core/Tab';
import MenuItem from '@material-ui/core/MenuItem';
import AppBar from '@material-ui/core/AppBar';
import {css} from 'react-emotion';
import {BarLoader} from 'react-spinners';
import "../../../css/OrderEdit.css"
import OverlayLoader from "../../utils/OverlayLoader"
import {
    OrderBasicDetailsForm,
    OrderShippingBillingDetailsForm,
    OrderCouponVendorAndProductDetailsForm,
    FinalOrderDisplayForm,
} from './OrderEdit/OrderEditWizardForms';
import SnackbarContentWrapper from "../../utils/Snackbar/SnackbarContentWrapper";
import Snackbar from "@material-ui/core/Snackbar";
// import {Values} from "redux-form-website-template";


const override = css`
    display: block;
    margin: 0 auto;
    border-color: red;
`;

let oldOrder = null;

const styles = theme => ({
    margin: {
        margin: theme.spacing.unit,
    },
    root: {
        display: 'flex',
        flexWrap: 'wrap',
        backgroundColor: theme.palette.background.paper,
    },
    formControl: {
        margin: theme.spacing.unit,
        minWidth: 120,
    },
});

const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));

class OrderEdit extends Component {

    constructor(props) {
        super();
        this.nextPage = this.nextPage.bind(this);
        this.previousPage = this.previousPage.bind(this);
        this._handleVendorChange = this._handleVendorChange.bind(this);
        this.state = {
            orderId: '',
            value: 1,
            open: false,
            variant: "",
            message: "",
            duration: 3000,
            couponInfo: {
                valid: false,
                status: "",
                said: true
            },
            updatedOrderDetails: null,
            updated: false,
            changeVendorSaid: true,
            appliedCouponSaid: true,
            loadingOverlay: false
        };
    }

    componentDidMount() {
        let order_id = this.props.match.params.id;
        this.setState({orderId: order_id});
        this.props.fetchOrder(order_id);
    }

    async navigateBack() {
        await sleep(500);
        this.props.history.replace(`/dashboard/order/${this.state.orderId}/details`);
        window.location.reload(true);
    }

    nextPage(values) {
        this.setState({value: this.state.value + 1});
    }

    previousPage() {
        this.setState({value: this.state.value - 1});
    }

    updateFormFields() {
        let updatedOrderDetails = this.state.updatedOrderDetails;

        this.props.changeFieldValue('vendor_title', updatedOrderDetails.vendor_title);
        this.props.changeFieldValue('vendor_state_id', updatedOrderDetails.vendor_state_id);
        this.props.changeFieldValue('vendor_addressline1', updatedOrderDetails.vendor_addressline1);
        this.props.changeFieldValue('vendor_addressline2', updatedOrderDetails.vendor_addressline2);
        this.props.changeFieldValue('vendor_city', updatedOrderDetails.vendor_city);
        this.props.changeFieldValue('vendor_zipcode', updatedOrderDetails.vendor_zipcode);
        this.props.changeFieldValue('vendor_tin', updatedOrderDetails.vendor_tin);
        this.props.changeFieldValue('vendor_tan', updatedOrderDetails.vendor_tan);
        this.props.changeFieldValue('vendor_cst', updatedOrderDetails.vendor_cst);
        this.props.changeFieldValue('vendor_gst_registration_no', updatedOrderDetails.vendor_gst_registration_no);

        this.props.changeArrayFieldValue('order_items', 0, 'title', updatedOrderDetails.order_items[0].title);
        this.props.changeArrayFieldValue('order_items', 0, 'vendor_product', updatedOrderDetails.order_items[0].vendor_product);
        this.props.changeArrayFieldValue('order_items', 0, 'price_excl_tax', updatedOrderDetails.order_items[0].price_excl_tax);
        this.props.changeArrayFieldValue('order_items', 0, 'discount_percent', updatedOrderDetails.order_items[0].discount_percent);
        this.props.changeArrayFieldValue('order_items', 0, 'discounted_price', updatedOrderDetails.order_items[0].discounted_price);
        this.props.changeArrayFieldValue('order_items', 0, 'tax_class', updatedOrderDetails.order_items[0].tax_class);
        this.props.changeArrayFieldValue('order_items', 0, 'tax_class_title', updatedOrderDetails.order_items[0].tax_class_title);
        this.props.changeArrayFieldValue('order_items', 0, 'tax_class_percent', updatedOrderDetails.order_items[0].tax_class_percent);
        this.props.changeArrayFieldValue('order_items', 0, 'weight_in_grams', updatedOrderDetails.order_items[0].weight_in_grams);
        this.props.changeArrayFieldValue('order_items', 0, 'tax_amount', updatedOrderDetails.order_items[0].tax_amount);
        this.props.changeArrayFieldValue('order_items', 0, 'item_total', updatedOrderDetails.order_items[0].item_total);
        this.props.changeArrayFieldValue('order_items', 0, 'universal_product_sku', updatedOrderDetails.order_items[0].universal_product_sku);
        this.props.changeArrayFieldValue('order_items', 0, 'vendor_sku', updatedOrderDetails.order_items[0].vendor_sku);
        this.props.changeArrayFieldValue('order_items', 0, 'hsn_code', updatedOrderDetails.order_items[0].hsn_code);
        this.props.changeArrayFieldValue('order_items', 0, 'hsn_code_title', updatedOrderDetails.order_items[0].hsn_code_title);

        if (this.state.updated) {
            this.setState({updated: false});
            if (!this.state.changeVendorSaid) {
                this.snackbarOpen("success", "Vendor Changed!");
                this.setState({changeVendorSaid: true})
            }
            if (!this.state.appliedCouponSaid) {
                this.snackbarOpen("success", "Coupon applied.!");
                this.setState({appliedCouponSaid: true})
            }
        }
    }

    checkVendorProductStock = (vendor) => {
        let vend_prod_stock_summ = this.props.vendor_prod_stock_summ;
        for (let i = 0; i < this.props.vend_products.length; i++) {
            let vend_prod = this.props.vend_products[i];
            if (vendor.id === vend_prod.vendor) {
                for (let j = 0; j < vend_prod_stock_summ.length; j++) {
                    let vpss = vend_prod_stock_summ[j];
                    if (vend_prod.id === vpss.vendor_product) {
                        if (vpss.quantity >= this.props.currentFormValues.order_items[0].quantity) {
                            return (<MenuItem key={vendor.id} value={vendor.id}>{vendor.title}</MenuItem>);
                        } else {
                            return (<MenuItem key={vendor.id} value={vendor.id} disabled>{vendor.title}</MenuItem>);
                        }
                    }
                }
            }
        }

    };

    calculateOrderValues(values) {
        let headers = {"Content-Type": "application/json"};
        let {token} = this.props;
        if (token) {
            headers["Authorization"] = `Token ${token}`;
        }
        let body = JSON.stringify({'order': values, 'order_update': false});
        let orderId = this.state.orderId;

        fetch(`/api/admin/dashboard/update/order/${orderId}/`, {headers, method: "POST", body})
            .then(res => {
                if (res.status < 500) {
                    return res.json().then(data => {
                        return {status: res.status, data};
                    })
                } else {
                    this.snackbarOpen("error", "Erver Error");
                    throw res;
                }
            })
            .then(res => {
                    this.setState({loadingOverlay: false});
                    if (res.status === 200) {
                        this.setState({updatedOrderDetails: res.data, updated: true});
                        this.updateFormFields();
                    } else if (res.status === 401 || res.status === 403) {
                        this.snackbarOpen("error", "Authorization Error !");
                        throw res.data;
                    }
                },
                // Note: it's important to handle errors here
                // instead of a catch() block so that we don't swallow
                // exceptions from actual bugs in components.
                // (error) => {
                //     this.setState({
                //         isLoaded: true,
                //         error
                //     });
                // }
            );
    }

    _handleVendorChange = event => {
        this.snackbarOpen("info", "Vendor Changing...");
        let value = event.target.value;
        this.props.changeFieldValue('vendor', value);
        let values = this.props.currentFormValues;
        for (let i = 0; i < this.props.vendors.length; i++) {
            let vendor = this.props.vendors[i];
            if (vendor.id === value) {
                for (let j = 0; j < this.props.vend_products.length; j++) {
                    let product = this.props.vend_products[j];
                    if (product.vendor === value) {
                        values.order_items[0].vendor_product = product.id;
                        break;
                    }
                }
            }
        }
        this.setState({changeVendorSaid: false});
        this.calculateOrderValues(values);
    };

    applyCoupon = (e) => {
        this.snackbarOpen("info", "Coupon Applying...");
        this.setState({appliedCouponSaid: false});
        let values = this.props.currentFormValues;
        this.calculateOrderValues(values);
    };

    _onCouponChange = (e) => {
        let couponCode = e.target.value;
        if (couponCode.length > 5) {
            this.snackbarOpen("info", "Coupon validating...");

            let headers = {"Content-Type": "application/json"};
            let {token} = this.props;
            if (token) {
                headers["Authorization"] = `Token ${token}`;
            }

            let values = this.props.currentFormValues;
            values['coupon_code'] = couponCode;
            let body = JSON.stringify({'order': values});

            return fetch(`/api/admin/dashboard/coupon/validate/`, {headers, method: "POST", body})
                .then(res => {
                    if (res.status < 500) {
                        return res.json().then(data => {
                            return {status: res.status, data};
                        })
                    } else {
                        this.snackbarOpen("error", "Server Error !");
                        throw res;
                    }
                })
                .then(res => {
                        this.setState({loadingOverlay: false});
                        if (res.status === 200) {
                            this.setState({couponInfo: res.data});
                            if (res.data.valid) {
                                this.snackbarOpen("success", "Coupon code valid.!");
                            } else {
                                this.snackbarOpen("error", "Coupon code not valid...!")
                            }
                        } else if (res.status === 401 || res.status === 403) {
                            this.snackbarOpen("error", "Authorization Error !");
                            throw res.data;
                        }
                    },
                    // Note: it's important to handle errors here
                    // instead of a catch() block so that we don't swallow
                    // exceptions from actual bugs in components.
                    // (error) => {
                    //     this.setState({
                    //         isLoaded: true,
                    //         error
                    //     });
                    // }
                );
        } else {
            this.setState({couponInfo: {valid: false, status: ""}});
        }
    };

    onSubmit = (values) => {
        this.snackbarOpen("info", "Order updating...");
        let order_update = true;
        if (this.state.couponInfo['valid'] !== true) {
            values['coupon_code'] = '';
        }
        if (oldOrder.vendor !== values.vendor) {
            this.props.updateOrder(values, order_update);
        } else {
            this.snackbarOpen("info", "No order details to update");
        }
    };

    orderUpdateSuccess() {
        this.snackbarOpen("success", "Order Updated.");
        this.navigateBack();
    }

    static propTypes = {
        changeFieldValue: PropTypes.func.isRequired
    };

    static childContextTypes = {
        changeFieldValue: PropTypes.func.isRequired
    };

    getChildContext() {
        return {changeFieldValue: this.props.changeFieldValue}
    }

    createSnackbar = (variant) => {
        return (<Snackbar
            anchorOrigin={{
                vertical: 'bottom',
                horizontal: 'center',
            }}
            open={this.state.open}
            autoHideDuration={this.state.duration}
            onClose={this.snackbarClose}
        >
            <SnackbarContentWrapper
                onClose={this.snackbarClose}
                variant={variant}
                message={this.state.message}
            />
        </Snackbar>);
    };

    snackbarOpen = (variant, message) => {
        this.setState({open: true});
        this.setState({variant: variant});
        this.setState({message: message});
        this.setState({loadingOverlay: true});
    };

    snackbarClose = (event, reason) => {
        if (reason === 'clickaway') {
            return;
        }

        this.setState({open: false});
        this.setState({loadingOverlay: false});
    };


    render() {
        const {error, loading, order, orderUpdated, vendors, currentFormValues, classes} = this.props;

        const isCouponValid = this.state.couponInfo['valid'];

        if (error) {
            return <div>Error! {error.message}</div>;
        }

        if (loading) {
            return (<div className='sweet-loading'>
                <BarLoader
                    className={override}
                    widthUnit={"%"}
                    width={100}
                    height={5}
                    heightUnit={"px"}
                    color={'#646464'}
                    loading={loading}
                />
            </div>);
        }

        const {value} = this.state;

        if (oldOrder === null && order !== undefined) {
            oldOrder = order;
        }

        if (orderUpdated !== undefined && orderUpdated === true) {
            this.orderUpdateSuccess();
        }

        const disableSubmit = currentFormValues !== undefined ? currentFormValues.order_items.length !== 1 : false;

        return (

            (typeof order !== "undefined") ?
                <div>
                    <h4>example-store!</h4>
                    <hr/>
                    <div style={{textAlign: "right"}}>
                        {this.props.user.username} (<a onClick={this.props.logout}>logout</a>)
                    </div>

                    <div className={classes.root} style={{padding: 15}}>
                        <h4>Order {order.id} Edit</h4>
                        <AppBar position='static' color="default">
                            <Tabs value={value}
                                  indicatorColor="primary"
                                  textColor="primary"
                                  scrollable
                                  scrollButtons="auto"
                                  id="order-edit-tabs">
                                <Tab value={1} label="Order Basic Info"/>
                                <Tab value={2} label="Shipping and Billing Info"/>
                                <Tab value={3} label="Coupon and Vendor and Product Info"/>
                                <Tab value={4} label="Final Order Info"/>
                            </Tabs>
                        </AppBar>
                        {value === 1 && <OrderBasicDetailsForm
                            cssClasses={classes}
                            onSubmit={this.nextPage}/>}
                        {value === 2 && <OrderShippingBillingDetailsForm
                            cssClasses={classes}
                            previousPage={this.previousPage}
                            onSubmit={this.nextPage}/>}
                        {value === 3 && <OrderCouponVendorAndProductDetailsForm
                            cssClasses={classes}
                            vendors={vendors}
                            checkVendorProductStock={this.checkVendorProductStock}
                            applyCoupon={this.applyCoupon}
                            snackbarOpen={this.snackbarOpen}
                            disableSubmit={disableSubmit}
                            isCouponValid={isCouponValid}
                            _onCouponChange={this._onCouponChange}
                            _handleVendorChange={this._handleVendorChange}
                            previousPage={this.previousPage}
                            onSubmit={this.nextPage}/>}
                        {value === 4 && <FinalOrderDisplayForm
                            cssClasses={classes}
                            initialFormValues={oldOrder}
                            currentFormValues={this.state.updatedOrderDetails || currentFormValues}
                            disableSubmit={disableSubmit}
                            previousPage={this.previousPage}
                            onSubmit={this.onSubmit}/>}
                        {/*<Values form="orderEditWizardForm"/>*/}
                    </div>


                    {this.state.open &&
                    <div>
                        {this.createSnackbar(this.state.variant)}
                    </div>
                    }
                    {this.state.loadingOverlay &&
                    <div>
                        {OverlayLoader}
                    </div>
                    }
                </div>
                :
                <div className='sweet-loading'>
                    <BarLoader
                        className={override}
                        widthUnit={"%"}
                        width={100}
                        height={5}
                        heightUnit={"px"}
                        color={'#646464'}
                        loading={true}
                    />
                </div>
        )
    }
}

OrderEdit.propTypes = {
    // onSubmit: PropTypes.func.isRequired,
    classes: PropTypes.object.isRequired,
};

OrderEdit = reduxForm({
    form: 'orderEditWizardForm',
    enableReinitialize: true
})(OrderEdit);

// // Decorate with connect to read form values
// const selector = formValueSelector('selectingFormValues'); // <-- same as form name
OrderEdit = connect(
    state => {
        let currentFormValues = getFormValues('orderEditWizardForm')(state);

        // // can select values individually
        // const coupon_code = selector(state, 'coupon_code');

        return {
            currentFormValues,
        }
    }
)(OrderEdit);

const mapStateToProps = state => {
    return {
        auth: state.auth,
        orders: state.orders.orders,
        order: state.orders.order,
        initialValues: state.orders.order,
        orderUpdated: state.orders.orderUpdated,
        vendors: state.orders.vendors,
        vend_products: state.orders.vend_products,
        vendor_prod_stock_summ: state.orders.vendor_prod_stock_summ,
        user: state.auth.user,
        token: state.auth.token,
        loading: state.orders.loading,
        error: state.orders.error
    }
};

const mapDispatchToProps = dispatch => {
    return {
        updateOrder: (values, order_update) => {
            dispatch(orders.updateOrder(values, order_update));
        },
        fetchOrder: (orderId) => {
            dispatch(orders.fetchOrder(orderId));
        },
        logout: () => dispatch(auth.logout()),
        // This will be passed as a property to this component
        changeFieldValue: function (fieldName, value) {
            dispatch(change('orderEditWizardForm', fieldName, value));
        },
        changeArrayFieldValue: function (arrayField, index, fieldName, value) {
            dispatch(change('orderEditWizardForm', `${arrayField}[${index}].${fieldName}`, value));
        }
    }
};


export default connect(mapStateToProps, mapDispatchToProps)(withStyles(styles)(OrderEdit));

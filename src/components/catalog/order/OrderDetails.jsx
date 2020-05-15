import React, {Component} from 'react';
import {connect} from 'react-redux';
import {auth} from "../../../actions/index";
import '../../../css/OrderDetails.css';
import {BarLoader} from 'react-spinners';
import {css} from 'react-emotion';
import SnackbarContentWrapper from "../../utils/Snackbar/SnackbarContentWrapper";
import Snackbar from "@material-ui/core/Snackbar";


const override = css`
    display: block;
    margin: 0 auto;
    border-color: red;
`;

class OrderDetails extends Component {

    componentDidMount() {
        let orderId = this.props.match.params.id;
        this.getOrderDetails(orderId);
    }

    state = {
        orderId: "",
        orderDetails: null,
        isLoading: true,
        error: null,
    };

    getOrderDetails(orderId) {
        let headers = {"Content-Type": "application/json"};
        let {token} = this.props.auth;

        if (token) {
            headers["Authorization"] = `Token ${token}`;
        }
        return fetch(`/api/admin/dashboard/order/${orderId}/`, {headers,})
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
                if (res.status === 200) {
                    this.setState({
                        orderDetails: res.data,
                        isLoading: false
                    });

                } else if (res.status === 401 || res.status === 403) {
                    this.snackbarOpen("error", "Authorization Error !");
                    this.setState({error: res.data});
                    throw res.data;
                }
            })
    }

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

    render() {
        const {error, isLoading, orderDetails} = this.state;

        const order = orderDetails;

        if (error) {
            return <div>Error! {error.message}</div>;
        }

        if (isLoading) {
            return (<div className='sweet-loading'>
                <BarLoader
                    className={override}
                    widthUnit={"%"}
                    width={100}
                    height={5}
                    heightUnit={"px"}
                    color={'#646464'}
                    loading={isLoading}
                />
            </div>);
        }
        return (

            (typeof order !== 'undefined') ?
                <div className={'order-details-main'}>
                    <h4>example-store!</h4>
                    <hr/>

                    <div style={{textAlign: "right"}}>
                        {this.props.user.username} (<a onClick={this.props.logout}>logout</a>)
                    </div>
                    <br/>

                    <table className="round-border table-one" cellPadding="0" cellSpacing="0">
                        <tbody>
                        <tr>
                            <td colSpan="2">
                                <h4>Order Details for #{order.id}</h4>
                                <p>Ordered on {order.order_date} </p>

                            </td>
                            <td colSpan="4">


                                <strong>Sold by: {order.vendor_title} </strong>
                                <div>
                                    {order.vendor_addressline1} <br/>
                                    {order.vendor_addressline2}
                                    <br/>
                                    {order.vendor_city} - {order.vendor_zipcode} <br/>
                                    {order.vendor_state} <br/>
                                    GST No. : {order.vendor_gst_registration_no} <br/>
                                    VAT / TIN : {order.vendor_tin} <br/>


                                </div>

                            </td>
                            <td colSpan="2" align="right">
                                <div style={{padding: '2px'}}>
                                    {/*<img src=''*/}
                                    {/*style={'width: 100px; display: inline-block'}/>*/}
                                </div>
                            </td>
                        </tr>
                        <tr className="order-details-head-row">
                            <td colSpan="3">
                                <h4>Shipping Address</h4>
                                <p>
                                    {order.shipping_name}
                                    <br/> {order.shipping_address_1}
                                    <br/> {order.shipping_address_2}
                                    <br/> {order.shipping_city_name} - {order.shipping_zip}
                                    <br/> {order.shipping_state}
                                    <br/>
                                    Email: {order.email}
                                    <br/> Ph: {order.phone}
                                    {/*<br/> GST Registration No. : {order.user.userprofile.gst_no}*/}

                                    <br/>
                                </p>
                            </td>
                            <td colSpan="3">
                                <h4>Billing Address</h4>
                                <p> {order.billing_name}
                                    <br/> {order.billing_address_1}
                                    <br/> {order.billing_address_2}
                                    <br/> {order.billing_city_name} - {order.billing_zip}
                                    <br/> {order.billing_state}
                                    <br/>
                                </p>
                            </td>
                            <td colSpan="2">

                                <h4>Availed Credit Amount</h4>
                                <p> {order.availed_credit_amount} </p>

                                {order.balance_payable_by_payment_method > 0 &&
                                <div>
                                    <h4>Payment Method</h4>
                                    <p> {order.payment_method} </p>
                                </div>
                                }

                                <h4>Order Status</h4>
                                <p> {order.status} </p>
                            </td>
                        </tr>
                        <tr className="heading">
                            <td>Item</td>
                            <td>Qty.</td>
                            <td>Price</td>
                            <td>Discounted Price</td>
                            <td>Tax Type</td>
                            <td>Tax Rate</td>
                            <td>Tax Amount</td>
                            <td>Total</td>
                        </tr>
                        {order.order_items.map((item, index) => (
                                <tr key={`order_item_${index}`}>
                                    <td>{item.title}<br/>
                                        <p>HSN Code: {item.hsn_code_title} </p>

                                        <p>Uni. product sku: {item.universal_product_sku}</p>

                                        <p>Vendor sku: {item.vendor_sku}</p>

                                    </td>
                                    <td>{item.quantity}</td>
                                    <td>{item.price_excl_tax}</td>
                                    <td>
                                        {item.discounted_price}
                                        <p>Percent:{item.discount_percent}%</p>
                                        <p>Price: {item.discounted_price}</p>
                                    </td>
                                    <td>
                                        {item.order_item_taxes.map((oi_tax, index) => (
                                                <div key={`oi_tax_${index}`}>
                                                    {oi_tax.tax_class_title}
                                                </div>
                                            )
                                        )}
                                    </td>
                                    <td>
                                        {item.order_item_taxes.map((oi_tax, index) => (
                                                <div key={`oi_tax_${index}`}>
                                                    {oi_tax.tax_class_percent}%
                                                </div>
                                            )
                                        )}
                                    </td>
                                    <td>
                                        {item.order_item_taxes.map((oi_tax, index) => (
                                                <div key={`oi_tax_${index}`}>
                                                    {oi_tax.tax_amount}
                                                </div>
                                            )
                                        )}
                                        <hr style={{margin: "0"}}/>
                                        {item.tax_amount}
                                    </td>
                                    <td>{item.item_total}</td>
                                </tr>
                            )
                        )}
                        </tbody>
                        <tfoot>
                        <tr className="order-details-head-row">
                            <td colSpan="4" align="center">
                                <h4>Order Summary</h4>
                            </td>
                            <td colSpan="3">

                                <li>
                                    Shipping Charges:
                                </li>

                                {order.coupon_code &&
                                <li>
                                    Coupon discount amount:
                                </li>
                                }


                                {order.entry_tax &&
                                <li>
                                    Entry Tax:
                                </li>
                                }


                                {order.payment_method === 'cod' &&
                                <li>
                                    Cash on Delivery charges:
                                </li>
                                }

                                {order.avail_credit &&
                                <li>
                                    Availed Credit Amount:
                                </li>
                                }
                                <li><strong>Grand Total:</strong></li>

                                {order.payment_method === 'cod' & order.balance_payable_by_payment_method > 0 &&
                                <li>
                                    <strong>Balance amount paid by payment method:</strong>
                                </li>
                                }
                            </td>
                            <td colSpan="1">
                                <li>
                                    {order.shipping_charges}
                                </li>
                                {order.coupon_code &&
                                <li>
                                    {order.coupon_discount_amount}
                                </li>
                                }

                                {order.entry_tax &&
                                <li>
                                    {order.entry_tax_amount}
                                </li>
                                }

                                {order.payment_method === 'cod' &&
                                <li>
                                    {order.cash_on_delivery_charges}
                                </li>
                                }

                                {order.avail_credit &&
                                <li>
                                    {order.availed_credit_amount}<br/>
                                </li>
                                }

                                <hr style={{margin: 0}}/>
                                <li>
                                    <strong>{order.order_total}</strong>
                                </li>

                                {order.payment_method === 'cod' & order.balance_payable_by_payment_method > 0 &&
                                <li>
                                    <strong>{order.balance_payable_by_payment_method}</strong>
                                </li>
                                }
                            </td>
                        </tr>
                        </tfoot>
                    </table>
                    {this.state.open &&
                    <div>
                        {this.createSnackbar(this.state.variant)}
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

const mapStateToProps = state => {
    return {
        auth: state.auth,
        user: state.auth.user,
        orderId: state.orders.orderId,
    }
};

const mapDispatchToProps = dispatch => {
    return {
        logout: () => dispatch(auth.logout()),
    }
};


export default connect(mapStateToProps, mapDispatchToProps)(OrderDetails);

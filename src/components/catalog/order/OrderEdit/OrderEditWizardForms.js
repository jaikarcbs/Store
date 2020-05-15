import React from 'react';
import {Field, FieldArray, reduxForm} from 'redux-form';
import validate from './validate';
import Typography from '@material-ui/core/Typography';
import '../../../../css/OrderDetails.css'
import {renderTextField, renderSelectField} from './renderField';


const OrderBasicDetails = props => {
    const {handleSubmit, cssClasses} = props;
    return (
        <form onSubmit={handleSubmit}>
            <div className={cssClasses.root}>
                <div>
                    <Field
                        className={cssClasses.formControl}
                        name="id"
                        id="id"
                        type="text"
                        readonly={true}
                        label="Order Id"
                        component={renderTextField}
                    />
                </div>
                <div>
                    <Field
                        name="user"
                        id="user"
                        readonly={true}
                        className={cssClasses.formControl}
                        type="text"
                        label="User"
                        component={renderTextField}
                    />
                </div>
                <div>
                    <Field
                        name="email"
                        id="email"
                        readonly={true}
                        className={cssClasses.formControl}
                        type="text"
                        label="Email"
                        component={renderTextField}
                    />
                </div>
                <div>
                    <Field
                        name="phone"
                        id="phone"
                        readonly={true}
                        className={cssClasses.formControl}
                        type="text"
                        label="Phone"
                        component={renderTextField}
                    />
                </div>
                <div>
                    <Field
                        name="vendor_title"
                        id="vendor_title"
                        readonly={true}
                        className={cssClasses.formControl}
                        type="text"
                        label="Vendor Title"
                        component={renderTextField}
                    />
                </div>
                <div>
                    <Field
                        name="payment_method"
                        id="payment_method"
                        readonly={true}
                        className={cssClasses.formControl}
                        type="text"
                        label="Payment Method"
                        component={renderTextField}
                    />
                </div>
                <div>
                    <Field
                        name="shipping_charges"
                        id="shipping_charges"
                        readonly={true}
                        className={cssClasses.formControl}
                        type="text"
                        label="Shipping Charges"
                        component={renderTextField}
                    />
                </div>
                <div>
                    <Field
                        name="order_total"
                        id="order_total"
                        readonly={true}
                        className={cssClasses.formControl}
                        type="text"
                        label="Order Total"
                        component={renderTextField}
                    />
                </div>
                <div>
                    <Field
                        name="comments"
                        id="comment"
                        className={cssClasses.formControl}
                        label="Comments"
                        multiline={true}
                        rows={2}
                        component={renderTextField}
                    />
                </div>
            </div>
            <div className={cssClasses.root}>
                <div>
                    <div className="font-small inline-block">
                        <button type="submit" className={`next ${cssClasses.formControl}`}>Next</button>
                    </div>
                </div>
            </div>
        </form>
    );
};

const OrderShippingBillingDetails = props => {
    const {handleSubmit, previousPage, cssClasses} = props;
    return (
        <Typography component="div" style={{padding: 8 * 3}}>
            {props.children}
            <form onSubmit={handleSubmit}>
                <div>
                    <strong>Shipping Info</strong>
                </div>
                <div className={cssClasses.root}>
                    <div>
                        <Field
                            name="shipping_name"
                            id="shipping_name"
                            className={cssClasses.formControl}
                            type="text"
                            label="Shipping Name"
                            component={renderTextField}
                        />
                    </div>
                    <div>
                        <Field
                            name="shipping_address_1"
                            id="shipping_address_1"
                            className={cssClasses.formControl}
                            type="text"
                            label="Shipping Address 1"
                            component={renderTextField}
                        />
                    </div>
                    <div>
                        <Field
                            name="shipping_address_2"
                            id="shipping_address_2"
                            className={cssClasses.formControl}
                            type="text"
                            label="Shipping Address 2"
                            component={renderTextField}
                        />
                    </div>
                    <div>
                        <Field
                            name="shipping_city"
                            id="shipping_city"
                            className={cssClasses.formControl}
                            readonly={true}
                            type="text"
                            label="Shipping City"
                            component={renderTextField}
                        />
                    </div>
                    <div>
                        <Field
                            name="shipping_city_name"
                            id="shipping_city_name"
                            className={cssClasses.formControl}
                            readonly={true}
                            type="text"
                            label="Shipping City Name"
                            component={renderTextField}
                        />
                    </div>
                    <div>
                        <Field
                            name="shipping_state"
                            id="shipping_state"
                            className={cssClasses.formControl}
                            readonly={true}
                            type="text"
                            label="Shipping State"
                            component={renderTextField}
                        />
                    </div>
                    <div>
                        <Field
                            name="shipping_state_name"
                            id="shipping_state_name"
                            className={cssClasses.formControl}
                            readonly={true}
                            type="text"
                            label="Shipping State Name"
                            component={renderTextField}
                        />
                    </div>
                    <div>
                        <Field
                            name="shipping_country"
                            id="shipping_country"
                            className={cssClasses.formControl}
                            readonly={true}
                            type="text"
                            label="Shipping Country"
                            component={renderTextField}
                        />
                    </div>
                    <div>
                        <Field
                            name="shipping_zip"
                            id="shipping_zip"
                            className={cssClasses.formControl}
                            type="text"
                            label="Shipping Zip"
                            component={renderTextField}
                        />
                    </div>
                </div>
                <div>
                    <strong>Billing Info</strong>
                </div>
                <div className={cssClasses.root}>
                    <div>
                        <Field
                            name="billing_name"
                            id="billing_name"
                            className={cssClasses.formControl}
                            type="text"
                            label="Billing Name"
                            component={renderTextField}
                        />
                    </div>
                    <div>
                        <Field
                            name="billing_address_1"
                            id="billing_address_1"
                            className={cssClasses.formControl}
                            type="text"
                            label="Billing Address 1"
                            component={renderTextField}
                        />
                    </div>
                    <div>
                        <Field
                            name="billing_address_2"
                            id="billing_address_2"
                            className={cssClasses.formControl}
                            type="text"
                            label="Billing Address 2"
                            component={renderTextField}
                        />
                    </div>
                    <div>
                        <Field
                            name="billing_city"
                            id="billing_city"
                            className={cssClasses.formControl}
                            readonly={true}
                            type="text"
                            label="Billing City"
                            component={renderTextField}
                        />
                    </div>
                    <div>
                        <Field
                            name="billing_city_name"
                            id="billing_city_name"
                            className={cssClasses.formControl}
                            readonly={true}
                            type="text"
                            label="Billing City Name"
                            component={renderTextField}
                        />
                    </div>
                    <div>
                        <Field
                            name="billing_state"
                            id="billing_state"
                            className={cssClasses.formControl}
                            readonly={true}
                            type="text"
                            label="Billing State"
                            component={renderTextField}
                        />
                    </div>
                    <div>
                        <Field
                            name="billing_state_name"
                            id="billing_state_name"
                            className={cssClasses.formControl}
                            readonly={true}
                            type="text"
                            label="Billing State Name"
                            component={renderTextField}
                        />
                    </div>
                    <div>
                        <Field
                            name="billing_country"
                            id="billing_country"
                            className={cssClasses.formControl}
                            readonly={true}
                            type="text"
                            label="Billing Country"
                            component={renderTextField}
                        />
                    </div>
                    <div>
                        <Field
                            name="billing_zip"
                            id="billing_zip"
                            className={cssClasses.formControl}
                            type="text"
                            label="Billing Zip"
                            component={renderTextField}
                        />
                    </div>
                </div>
                <div className={cssClasses.root}>
                    <div className="col-md-3 font-small inline-block">
                        <button type="button" className={`previous ${cssClasses.formControl}`}
                                onClick={previousPage}>Previous
                        </button>
                    </div>
                    <div className="col-md-3 font-small inline-block">
                        <button type="submit" className={`next ${cssClasses.formControl}`}>Next</button>
                    </div>
                </div>
            </form>
        </Typography>
    );
};

const renderOrderItems = ({fields, cssClasses}) => (
    <div>
        {fields.map((field, index) => (
            <div key={index}>
                <h4>Product #{index + 1}</h4>
                <div className={cssClasses.root}>
                    <div>
                        <Field
                            name={`${field}.title`}
                            id={`${field}.title`}
                            className={cssClasses.formControl}
                            type="text"
                            readonly={true}
                            label="Product Title"
                            component={renderTextField}
                        />
                    </div>
                    <div>
                        <Field
                            name={`${field}.vendor_product`}
                            id={`${field}.vendor_product`}
                            className={cssClasses.formControl}
                            type="text"
                            readonly={true}
                            label="Vendor Product"
                            component={renderTextField}
                        />
                    </div>
                    <div>
                        <Field
                            name={`${field}.quantity`}
                            id={`${field}.quantity`}
                            className={cssClasses.formControl}
                            type="text"
                            readonly={true}
                            label="Quantity"
                            component={renderTextField}
                        />
                    </div>
                    <div>
                        <Field
                            name={`${field}.discount_percent`}
                            id={`${field}.discount_percent`}
                            className={cssClasses.formControl}
                            type="text"
                            readonly={true}
                            label="Discount Percent"
                            component={renderTextField}
                        />
                    </div>
                    <div>
                        <Field
                            name={`${field}.discounted_price`}
                            id={`${field}.discounted_price`}
                            className={cssClasses.formControl}
                            type="text"
                            readonly={true}
                            label="Discount Price"
                            component={renderTextField}
                        />
                    </div>
                    <div>
                        <Field
                            name={`${field}.tax_amount`}
                            id={`${field}.tax_amount`}
                            className={cssClasses.formControl}
                            type="text"
                            readonly={true}
                            label="Tax Amount"
                            component={renderTextField}
                        />
                    </div>
                    <div>
                        <Field
                            name={`${field}.item_total`}
                            id={`${field}.item_total`}
                            className={cssClasses.formControl}
                            type="text"
                            readonly={true}
                            label="Item Total"
                            component={renderTextField}
                        />
                    </div>
                </div>
            </div>
        ))}
    </div>
);

const OrderCouponVendorAndProductDetails = props => {
    const {
        handleSubmit, _handleVendorChange, vendors, checkVendorProductStock, applyCoupon, isCouponValid, snackbarOpen,
        _onCouponChange, pristine, reset, previousPage, submitting, disableSubmit, cssClasses
    } = props;

    if (isCouponValid) {
        snackbarOpen("success", "Coupon valid.!")
    }
    return (
        <form onSubmit={handleSubmit}>
            <div className={cssClasses.root}>
                <div>
                    <div className="inline-block">
                        <Field
                            name="coupon_code"
                            id="coupon_code"
                            className={`${cssClasses.formControl} upper-input`}
                            type="text"
                            label="Coupon Code"
                            onChange={e => {
                                _onCouponChange(e);
                            }}
                            component={renderTextField}
                        />
                    </div>
                    {isCouponValid &&
                    <div className="font-small inline-block">
                        <button type="button" className={cssClasses.formControl} onClick={applyCoupon}
                                disabled={disableSubmit}>
                            Apply
                        </button>
                    </div>
                    }
                </div>
                <Field
                    name="vendor"
                    id="vendor"
                    label="Vendor"
                    cssClasses={cssClasses}
                    component={renderSelectField}
                    disabled={disableSubmit}
                    _onChange={_handleVendorChange}
                    vendors={vendors}
                    checkVendorProductStock={checkVendorProductStock}
                />
                <Field
                    name="vendor_title"
                    id="vendor_title"
                    className={cssClasses.formControl}
                    readonly={true}
                    type="text"
                    label="Vendor Title"
                    component={renderTextField}
                />
            </div>
            <div className={cssClasses.root}>
                <FieldArray
                    name='order_items'
                    id='order_items'
                    className={cssClasses.formControl}
                    cssClasses={cssClasses}
                    label='Order Items'
                    component={renderOrderItems}
                />
            </div>
            <div className={cssClasses.root}>
                <button type="button" className={`previous ${cssClasses.formControl}`}
                        onClick={previousPage}>Previous
                </button>
                <button type="submit" className={`next ${cssClasses.formControl}`}>Next</button>
                <button type="button" className={cssClasses.formControl} disabled={pristine || submitting}
                        onClick={reset}>Undo Changes
                </button>
            </div>
        </form>
    );
};

const FinalOrderDisplay = props => {
    const {
        handleSubmit, initialFormValues, currentFormValues, pristine, previousPage, submitting,
        disableSubmit, cssClasses
    } = props;
    const order = initialFormValues;
    return (
        <form onSubmit={handleSubmit}>
            <div className={cssClasses.root}>
                <div className={'col-md-6'}>
                    <div className='order-box'>
                        <table className="round-border table-one" cellPadding="0" cellSpacing="0">
                            <tbody>
                            <tr>
                                <td colSpan="2">
                                    <h4>Existing Order Details for #{order.id}</h4>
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
                    </div>
                </div>
                <div className={'col-md-6'}>
                    <div className='order-box'>
                        <table className="round-border table-one" cellPadding="0" cellSpacing="0">
                            <tbody>
                            <tr>
                                <td colSpan="2">
                                    <h4>Edited Order Details for #{currentFormValues.id}</h4>
                                    <p>Ordered on {currentFormValues.order_date} </p>

                                </td>
                                <td colSpan="4">


                                    <strong>Sold by: {currentFormValues.vendor_title} </strong>
                                    <div>
                                        {currentFormValues.vendor_addressline1} <br/>
                                        {currentFormValues.vendor_addressline2}
                                        <br/>
                                        {currentFormValues.vendor_city} - {currentFormValues.vendor_zipcode} <br/>
                                        {currentFormValues.vendor_state} <br/>
                                        GST No. : {currentFormValues.vendor_gst_registration_no} <br/>
                                        VAT / TIN : {currentFormValues.vendor_tin} <br/>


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
                                        {currentFormValues.shipping_name}
                                        <br/> {currentFormValues.shipping_address_1}
                                        <br/> {currentFormValues.shipping_address_2}
                                        <br/> {currentFormValues.shipping_city_name} - {currentFormValues.shipping_zip}
                                        <br/> {currentFormValues.shipping_state}
                                        <br/>
                                        Email: {currentFormValues.email}
                                        <br/> Ph: {currentFormValues.phone}
                                        {/*<br/> GST Registration No. : {currentFormValues.user.userprofile.gst_no}*/}

                                        <br/>
                                    </p>
                                </td>
                                <td colSpan="3">
                                    <h4>Billing Address</h4>
                                    <p> {currentFormValues.billing_name}
                                        <br/> {currentFormValues.billing_address_1}
                                        <br/> {currentFormValues.billing_address_2}
                                        <br/> {currentFormValues.billing_city_name} - {currentFormValues.billing_zip}
                                        <br/> {currentFormValues.billing_state}
                                        <br/>
                                    </p>
                                </td>
                                <td colSpan="2">

                                    <h4>Availed Credit Amount</h4>
                                    <p> {currentFormValues.availed_credit_amount} </p>

                                    {currentFormValues.balance_payable_by_payment_method > 0 &&
                                    <div>
                                        <h4>Payment Method</h4>
                                        <p> {currentFormValues.payment_method} </p>
                                    </div>
                                    }

                                    <h4>currentFormValues Status</h4>
                                    <p> {currentFormValues.status} </p>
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
                            {currentFormValues.order_items.map((item, index) => (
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

                                    {currentFormValues.coupon_code &&
                                    <li>
                                        Coupon discount amount:
                                    </li>
                                    }


                                    {currentFormValues.entry_tax &&
                                    <li>
                                        Entry Tax:
                                    </li>
                                    }


                                    {currentFormValues.payment_method === 'cod' &&
                                    <li>
                                        Cash on Delivery charges:
                                    </li>
                                    }

                                    {currentFormValues.avail_credit &&
                                    <li>
                                        Availed Credit Amount:
                                    </li>
                                    }
                                    <li><strong>Grand Total:</strong></li>

                                    {currentFormValues.payment_method === 'cod' & currentFormValues.balance_payable_by_payment_method > 0 &&
                                    <li>
                                        <strong>Balance amount paid by payment method:</strong>
                                    </li>
                                    }
                                </td>
                                <td colSpan="1">
                                    <li>
                                        {currentFormValues.shipping_charges}
                                    </li>
                                    {currentFormValues.coupon_code &&
                                    <li>
                                        {currentFormValues.coupon_discount_amount}
                                    </li>
                                    }

                                    {currentFormValues.entry_tax &&
                                    <li>
                                        {currentFormValues.entry_tax_amount}
                                    </li>
                                    }

                                    {currentFormValues.payment_method === 'cod' &&
                                    <li>
                                        {currentFormValues.cash_on_delivery_charges}
                                    </li>
                                    }

                                    {currentFormValues.avail_credit &&
                                    <li>
                                        {currentFormValues.availed_credit_amount}<br/>
                                    </li>
                                    }

                                    <hr style={{margin: 0}}/>
                                    <li>
                                        <strong>{currentFormValues.order_total}</strong>
                                    </li>

                                    {currentFormValues.payment_method === 'cod' & currentFormValues.balance_payable_by_payment_method > 0 &&
                                    <li>
                                        <strong>{currentFormValues.balance_payable_by_payment_method}</strong>
                                    </li>
                                    }
                                </td>
                            </tr>
                            </tfoot>
                        </table>
                    </div>
                </div>
            </div>
            <div className={cssClasses.root}>
                <button type="button" className={`previous ${cssClasses.formControl}`} onClick={previousPage}>Previous
                </button>
                <button type="submit" className={cssClasses.formControl}
                        disabled={disableSubmit || pristine || submitting}>Submit
                </button>
            </div>
        </form>
    );
};


export const OrderBasicDetailsForm = reduxForm({
    form: 'orderEditWizardForm', //    <------ same form name
    destroyOnUnmount: false, //        <------ preserve form data
    forceUnregisterOnUnmount: true, // <------ unregister fields on unmount
    keepDirtyOnReinitialize: true,
    validate,
    enableReinitialize: true,
})(OrderBasicDetails);

export const OrderShippingBillingDetailsForm = reduxForm({
    form: 'orderEditWizardForm', //    <------ same form name
    destroyOnUnmount: false, //        <------ preserve form data
    forceUnregisterOnUnmount: true, // <------ unregister fields on unmount
    keepDirtyOnReinitialize: true,
    validate,
    enableReinitialize: true,
})(OrderShippingBillingDetails);

export const OrderCouponVendorAndProductDetailsForm = reduxForm({
    form: 'orderEditWizardForm', //    <------ same form name
    destroyOnUnmount: false, //        <------ preserve form data
    forceUnregisterOnUnmount: true, // <------ unregister fields on unmount
    keepDirtyOnReinitialize: true,
    validate,
    enableReinitialize: true,
})(OrderCouponVendorAndProductDetails);

export const FinalOrderDisplayForm = reduxForm({
    form: 'orderEditWizardForm', //    <------ same form name
    destroyOnUnmount: false, //        <------ preserve form data
    forceUnregisterOnUnmount: true, // <------ unregister fields on unmount
    keepDirtyOnReinitialize: true,
    validate,
    enableReinitialize: true,
})(FinalOrderDisplay);


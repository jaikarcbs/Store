import {
    FETCH_BEGIN,
    FETCH_SUCCESS,
    FETCH_FAILURE
} from '../actions/orders';

const initialState = {
    orders: [],
    loading: false,
    error: null,
    vendors: [],
};


export default function orders(state = initialState, action) {

    switch (action.type) {

        case FETCH_BEGIN:
            // Mark the state as "loading" so we can show a spinner or something
            // Also, reset any errors. We're starting fresh.
            return {
                ...state,
                loading: true,
                error: null
            };

        case FETCH_SUCCESS:
            // All done: set loading "false".
            // Also, replace the items with the ones from the server
            return {
                ...state,
                loading: false,
                order: action.payload.data
            };

        case FETCH_FAILURE:
            // The request failed, but it did stop, so set loading to "false".
            // Save the error, and we can display it somewhere
            // Since it failed, we don't have items to display anymore, so set it empty.
            // This is up to you and your app though: maybe you want to keep the items
            // around! Do whatever seems right.
            return {
                ...state,
                loading: false,
                error: action.payload.error,
            };


        case 'FETCH_ORDERS':
            return {...state, orders: state.orders.concat(action.orders)};

        case 'SET_ORDER_ID':
            return {...state, orderId: action.orderId, updateOrderId: action.updateOrderId};

        case 'GET_ORDER':
            return {
                ...state, order: action.order, vendors: action.vendors, vend_products: action.vend_products,
                vendor_prod_stock_summ: action.vendor_prod_stock_summ
            };

        case 'UPDATE_ORDER':
            return {...state, order: action.order, orderUpdated: action.orderUpdated};

        default:
            return state;
    }
}
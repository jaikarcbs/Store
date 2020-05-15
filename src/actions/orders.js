import {orders} from "./index";

export const FETCH_BEGIN = 'FETCH_BEGIN';
export const FETCH_SUCCESS = 'FETCH_SUCCESS';
export const FETCH_FAILURE = 'FETCH_FAILURE';


export const fetchBegin = () => ({
    type: FETCH_BEGIN
});

export const fetchSuccess = data => ({
    type: FETCH_SUCCESS,
    payload: {data}
});

export const fetchError = error => ({
    type: FETCH_FAILURE,
    payload: {error}
});

// Handle HTTP errors since fetch won't.
// function handleErrors(response) {
//   if (!response.ok) {
//     throw Error(response.statusText);
//   }
//   return response;
// }

export const fetchOrders = () => {
    return (dispatch, getState) => {
        let headers = {"Content-Type": "application/json"};
        let {token} = getState().auth;

        if (token) {
            headers["Authorization"] = `Token ${token}`;
        }

        dispatch(fetchBegin());
        return fetch("/api/admin/dashboard/orders/", {headers,})
            .then(res => {
                if (res.status < 500) {
                    return res.json().then(data => {
                        return {status: res.status, data};
                    })
                } else {
                    console.log("Server Error!");
                    throw res;
                }
            })
            .then(res => {
                if (res.status === 200) {
                    dispatch(fetchSuccess(res.data));
                    if (res.data.next !== null) {
                        let len = res.data.next.lastIndexOf('=');
                        let next = res.data.next;
                        let page_no = next.substr(len + 1);
                        if (page_no)
                            dispatch(orders.fetchOrdersPage(page_no));
                    }
                    return dispatch({
                        type: 'FETCH_ORDERS',
                        orders: res.data.results,
                        next: res.data.next,
                        previous: res.data.previous,
                        count: res.data.count
                    });
                } else if (res.status === 401 || res.status === 403) {
                    dispatch({type: "AUTHENTICATION_ERROR", data: res.data});
                    throw res.data;
                }
            })
            .catch(error => dispatch(fetchError(error)));
    }
};

export const fetchOrdersPage = (page) => {
    return (dispatch, getState) => {
        let headers = {"Content-Type": "application/json"};
        let {token} = getState().auth;

        if (token) {
            headers["Authorization"] = `Token ${token}`;
        }

        return fetch(`/api/admin/dashboard/orders/?page=${page}`, {headers,})
            .then(res => {
                if (res.status < 500) {
                    return res.json().then(data => {
                        return {status: res.status, data};
                    })
                } else {
                    console.log("Server Error!");
                    throw res;
                }
            })
            .then(res => {
                if (res.status === 200) {
                    if (res.data.next !== null) {
                        let len = res.data.next.lastIndexOf('=');
                        let next = res.data.next;
                        let page_no = next.substr(len + 1);
                        if (page_no)
                            dispatch(orders.fetchOrdersPage(page_no));
                    }
                    return dispatch({
                        type: 'FETCH_ORDERS',
                        orders: res.data.results,
                        next: res.data.next,
                        previous: res.data.previous,
                        count: res.data.count
                    });
                } else if (res.status === 401 || res.status === 403) {
                    dispatch({type: "AUTHENTICATION_ERROR", data: res.data});
                    throw res.data;
                }
            })
    }
};

export const fetchOrder = (orderId) => {
    return (dispatch, getState) => {
        let headers = {"Content-Type": "application/json"};
        let {token} = getState().auth;

        if (token) {
            headers["Authorization"] = `Token ${token}`;
        }
        dispatch(fetchBegin());
        return fetch(`/api/admin/dashboard/order/${orderId}/`, {headers,})
            .then(res => {
                if (res.status < 500) {
                    return res.json().then(data => {
                        return {status: res.status, data};
                    })
                } else {
                    console.log("Server Error!");
                    throw res;
                }
            })
            .then(res => {
                if (res.status === 200) {
                    dispatch(fetchSuccess(res.data));
                    let order = res.data;
                    if (Object.keys(order.order_items).length === 1) {
                        let productId = order.order_items[0].vendor_product;
                        return fetch(`/api/admin/dashboard/vendor/product/${productId}/vendors/`, {headers,})
                            .then(res => {
                                if (res.status < 500) {
                                    return res.json().then(data => {
                                        return {status: res.status, data};
                                    })
                                } else {
                                    console.log("Server Error!");
                                    throw res;
                                }
                            })
                            .then(res => {
                                if (res.status === 200) {
                                    return dispatch({
                                        type: 'GET_ORDER',
                                        order: order,
                                        vendors: res.data.vendors,
                                        vend_products: res.data.products,
                                        vendor_prod_stock_summ: res.data.vendor_prod_stock_summ,
                                    });
                                } else if (res.status === 401 || res.status === 403) {
                                    dispatch({type: "AUTHENTICATION_ERROR", data: res.data});
                                    throw res.data;
                                }
                            })
                    }
                } else if (res.status === 401 || res.status === 403) {
                    dispatch({type: "AUTHENTICATION_ERROR", data: res.data});
                    throw res.data;
                }
            })
            .catch(error => dispatch(fetchError(error)));
    };
};

export const updateOrder = (values, order_update) => {
    return (dispatch, getState) => {

        let headers = {"Content-Type": "application/json"};
        let {token} = getState().auth;

        if (token) {
            headers["Authorization"] = `Token ${token}`;
        }

        let body = JSON.stringify({'order': values, 'order_update': order_update});
        let orderId = values.id;

        return fetch(`/api/admin/dashboard/update/order/${orderId}/`, {headers, method: "POST", body})
            .then(res => {
                if (res.status < 500) {
                    return res.json().then(data => {
                        return {status: res.status, data};
                    })
                } else {
                    console.log("Server Error!");
                    throw res;
                }
            })
            .then(res => {
                if (res.status === 200) {
                    return dispatch({type: 'UPDATE_ORDER', order: res.data, orderUpdated: order_update});
                } else if (res.status === 401 || res.status === 403) {
                    dispatch({type: "AUTHENTICATION_ERROR", data: res.data});
                    throw res.data;
                }
            })
    }
};

import { combineReducers } from 'redux';
import CatalogOrders from "./catalog/order/CatalogOrders";
import OrderDetails from "./catalog/order/OrderDetails";
import OrderEdit from "./catalog/order/OrderEdit";


const catalogApp = combineReducers({
    CatalogOrders, OrderDetails, OrderEdit,
});

export default catalogApp;
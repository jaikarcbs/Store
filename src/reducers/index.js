import {combineReducers} from 'redux';
import orders from "./orders";
import auth from "./auth";
import {reducer as reduxFormReducer} from "redux-form";


const catalogApp = combineReducers({
    orders, auth, form: reduxFormReducer,
});

export default catalogApp;
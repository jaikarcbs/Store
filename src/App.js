import React, {Component} from 'react';
import {Route, Switch, BrowserRouter, Redirect} from 'react-router-dom';
import {Provider, connect} from "react-redux";
import {createStore, applyMiddleware} from "redux";
import thunk from "redux-thunk";
import {auth} from "./actions";
import catalogApp from "./reducers";
import CatalogOrders from "./components/catalog/order/CatalogOrders";
import OrderDetails from "./components/catalog/order/OrderDetails";
import OrderEdit from "./components/catalog/order/OrderEdit";
import NotFound from "./components/NotFound";
import Login from "./components/accounts/Login";
import {css} from 'react-emotion';
import {BarLoader} from 'react-spinners';
import './index.css';
// import './css/style.css';
// import '../node_modules/bootstrap/dist/css/bootstrap.css';
// import Register from "./components/Register";

let store = createStore(catalogApp, applyMiddleware(thunk));

const override = css`
    display: block;
    margin: 0 auto;
    border-color: red;
`;

class RootContainerComponent extends Component {

    componentDidMount() {
        this.props.loadUser();
    }

    PrivateRoute = ({component: ChildComponent, ...rest}) => {
        return <Route {...rest} render={props => {
            if (this.props.auth.isLoading) {
                return (<div className='sweet-loading'>
                    <BarLoader
                        className={override}
                        widthUnit={"%"}
                        width={100}
                        height={5}
                        heightUnit={"px"}
                        color={'#646464'}
                        loading={this.props.auth.isLoading}
                    />
                </div>);
            } else if (!this.props.auth.isAuthenticated) {
                return <Redirect to="/login"/>;
            } else {
                return <ChildComponent {...props} />
            }
        }}/>
    };

    render() {
        let {PrivateRoute} = this;
        return (
            <BrowserRouter>
                <Switch>
                    <Route exact path="/"/>
                    <PrivateRoute exact path="/dashboard/orders" component={CatalogOrders}/>
                    <PrivateRoute exact path="/dashboard/order/:id/edit" component={OrderEdit}/>
                    <PrivateRoute exact path="/dashboard/order/:id/details" component={OrderDetails}/>
                    {/*<Route exact path="/register" component={Register}/>*/}
                    <Route exact path="/login" component={Login}/>
                    <Route component={NotFound}/>
                </Switch>
            </BrowserRouter>
        );
    }
}

const mapStateToProps = state => {
    return {
        auth: state.auth,
    }
};

const mapDispatchToProps = dispatch => {
    return {
        loadUser: () => {
            return dispatch(auth.loadUser());
        }
    }
};

let RootContainer = connect(mapStateToProps, mapDispatchToProps)(RootContainerComponent);

export default class App extends Component {
    render() {
        return (
            <Provider store={store}>
                <RootContainer/>
            </Provider>
        )
    }
}
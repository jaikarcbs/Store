import React, {Component} from 'react';
import {connect} from 'react-redux';
import {withRouter} from "react-router-dom";
import {orders, auth} from "../../../actions/index";
import ReactTable from "react-table";
import 'react-table/react-table.css';
import matchSorter from 'match-sorter'
import Edit from '@material-ui/icons/Edit';
import moment from 'moment';


class CatalogOrders extends Component {

    componentDidMount() {
        this.props.fetchOrder();
    }

    state = {
        updateOrderId: null,
        redirect: false
    };

    // setRedirect = () => {
    //     this.setState({
    //         redirect: true
    //     })
    // };

    // selectForView = (index) => {
    //     // let order = this.props.orders[index];
    //     this.props.history.push("/dashboard/orders");
    // };
    //
    // selectForEdit = (index) => {
    //     // let order = this.props.orders[index];
    //     this.props.history.push("/dashboard/orders");
    // };

    render() {
        const {orders, loading} = this.props;
        return (
            <div>
                <h4>example-store!</h4>
                <hr/>

                <div style={{textAlign: "right"}}>
                    {this.props.user.username} (<a onClick={this.props.logout}>logout</a>)
                </div>

                <h5>Orders</h5>
                <ReactTable
                    // manual // Forces table not to paginate or sort automatically, so we can handle it server-side
                    filterable
                    defaultFilterMethod={(filter, row) =>
                        String(row[filter.id]) === filter.value}

                    showPageJump={true}
                    showPaginationTop={false}
                    showPaginationBottom={true}
                    showPageSizeOptions={false}
                    // pages={pages} // Display the total number of pages
                    loading={loading} // Display the loading overlay when we need it
                    // pageSizeOptions={[]}
                    onPageChange={(pageIndex) => {
                    }}

                    defaultPageSize={10}
                    className="-striped -highlight"

                    data={orders}
                    columns={[
                        {
                            Header: "",
                            columns: [
                                {
                                    Header: "Order Id",
                                    accessor: "id",
                                    id: "id",
                                    filterMethod: (filter, rows) =>
                                        matchSorter(rows, filter.value, {keys: ["id"]}),
                                    filterAll: true,
                                    Cell: row => (
                                        <div style={{
                                            width: "100%",
                                            height: "100%",
                                            textAlign: "center"
                                        }}>
                                            <a href={`/dashboard/order/${row.original.id}/details`}>{row.original.id}</a>
                                            {/*<Button title="Go back" style={{textAlign: "center", display:"inline-block"}}*/}
                                            {/*onPress={() => this.props.navigation.goBack()} />*/}
                                        </div>
                                    ),
                                    width: 100,
                                },
                                {
                                    Header: "Order Date",
                                    accessor: "order_date",
                                    id: 'order_date',
                                    filterMethod: (filter, rows) =>
                                        matchSorter(rows, filter.value, {keys: ["order_date"]}),
                                    filterAll: true,
                                    Cell: props => (
                                        <div>
                                            {/*<span>{moment.utc(props.original.order_date).format('MMM Do YY (dddd)')}</span>*/}
                                            <span>{moment.utc(props.original.order_date).format('llll')}</span>
                                        </div>
                                    ),
                                    width: 200,
                                },
                                {
                                    Header: "Customer",
                                    accessor: "email",
                                    id: 'email',
                                    filterMethod: (filter, rows) =>
                                        matchSorter(rows, filter.value, {keys: ["email"]}),
                                    filterAll: true,
                                    width: 200,
                                },
                                {
                                    Header: "Vendor",
                                    accessor: "vendor_title",
                                    id: 'vendor_title',
                                    filterMethod: (filter, rows) =>
                                        matchSorter(rows, filter.value, {keys: ["vendor_title"]}),
                                    filterAll: true,
                                    width: 200,
                                },
                                {
                                    Header: "Payment method",
                                    accessor: "payment_method",
                                    id: 'payment_method',
                                    filterMethod: (filter, rows) =>
                                        matchSorter(rows, filter.value, {keys: ["payment_method"]}),
                                    filterAll: true,
                                    Cell: row => (
                                        <span style={{'text-transform': 'capitalize'}}>
                                            {row.original.payment_method &&
                                            row.original.payment_method.replace(new RegExp('_', 'g'), ' ')
                                            }
                                        </span>
                                    ),
                                    width: 120,
                                },
                                {
                                    Header: "Order Total",
                                    accessor: "order_total",
                                    id: 'order_total',
                                    filterMethod: (filter, rows) =>
                                        matchSorter(rows, filter.value, {keys: ["order_total"]}),
                                    filterAll: true,
                                    width: 120,
                                },
                                {
                                    Header: "Order Items",
                                    accessor: "order_items",
                                    id: 'order_items',
                                    filterMethod: (filter, rows) =>
                                        matchSorter(rows, filter.value, {keys: ["order_items"]}),
                                    filterAll: true,
                                    Cell: row => (
                                        <div>
                                            {row.original.order_items.map((item) => (
                                                <li>{item.title}</li>
                                            ))}
                                        </div>
                                    )
                                },
                                {
                                    Header: "Action",
                                    filterMethod: {},
                                    Cell: row => (
                                        <div style={{
                                            width: "100%",
                                            height: "100%",
                                            textAlign: "center"
                                        }}>
                                            <a href={`/dashboard/order/${row.original.id}/edit`}><Edit/></a>
                                        </div>
                                    ),
                                    width: 100
                                }
                            ]
                        },
                    ]}
                />
            </div>
        )
    }
}

const mapStateToProps = state => {
    return {
        auth: state.auth,
        orders: state.orders.orders,
        user: state.auth.user,
        loading: state.orders.loading,
        error: state.orders.error
    }
};

const mapDispatchToProps = dispatch => {
    return {
        fetchOrder: () => {
            dispatch(orders.fetchOrders());
        },
        logout: () => dispatch(auth.logout()),
    }
};

export default connect(mapStateToProps, mapDispatchToProps)(withRouter(CatalogOrders));

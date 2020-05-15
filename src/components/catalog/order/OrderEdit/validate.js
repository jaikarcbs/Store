export default function (values) {
    const errors = {};
    const requiredFields = [
        'comments',
        'shipping_name',
        'shipping_address_1',
        'shipping_address_2',
        'shipping_zip',
        'billing_name',
        'billing_address_1',
        'billing_address_2',
        'billing_zip',
        'vendor',
    ];
    requiredFields.forEach(field => {
        if (!values[field]) {
            errors[field] = 'Required';
        }
    });
    return errors;
};

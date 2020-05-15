import React from 'react';
import TextField from '@material-ui/core/TextField';
import RadioGroup from '@material-ui/core/RadioGroup';
import Checkbox from '@material-ui/core/Checkbox';
import InputLabel from '@material-ui/core/InputLabel';
import FormHelperText from '@material-ui/core/FormHelperText';
import FormControl from '@material-ui/core/FormControl';
import Select from '@material-ui/core/Select';

const renderTextField = (
    {input, label, type, id, value, className, multiline, rows, required, readonly, meta: {touched, error}, ...custom},
) => (
    <TextField
        id={id}
        label={label}
        type={type}
        className={className}
        error={error && touched}
        helperText={touched && error}
        disabled={readonly}
        required={required}
        multiline={multiline}
        rows={rows}
        value={value}
        {...input}
        {...custom}
    />
);

const renderTextFieldSelect = (
    {input, label, type, id, value, inputProps, SelectProps, onChange, readonly, meta: {touched, error}, ...custom},
) => (

    <TextField
        id={id}
        select
        label={label}
        value={value}
        error={error && touched}
        helperText={touched && error}
        disabled={readonly}
        SelectProps={SelectProps}
        onChange={onChange}
        inputProps={inputProps}
        margin="normal"
    >
        {inputProps.map(option => (
            <option key={option.id} value={option.id}>
                {option.title}
            </option>
        ))}
    </TextField>
);

const renderCheckbox = ({input, label}) => (
    <Checkbox
        label={label}
        checked={!!input.value}
        onCheck={input.onChange}
    />
);

const renderRadioGroup = ({input, ...rest}) => (
    <RadioGroup
        {...input}
        {...rest}
        valueSelected={input.value}
        onChange={(event, value) => input.onChange(value)}
    />
);

const renderSelectField = (
    {input, label, cssClasses, vendors, checkVendorProductStock, _onChange, meta: {touched, error}, ...custom},) => (
    <FormControl required className={cssClasses.formControl}>
        <InputLabel htmlFor="vendor-required">Vendor</InputLabel>
        <Select
            {...input}
            {...custom}
            onChange={_onChange}
            name={label}
            inputProps={{
                id: `${label}-required`,
            }}
        >
            {vendors.map(option => (
                checkVendorProductStock(option)
            ))}
        </Select>
        <FormHelperText>{touched && error}</FormHelperText>
    </FormControl>
);

export {
    renderTextField,
    renderTextFieldSelect,
    renderCheckbox,
    renderRadioGroup,
    renderSelectField,
}
import { forwardRef, type ReactNode } from "react";
import { TextField, type TextFieldProps } from "@mui/material";
import type { FieldError } from "react-hook-form";
import type { GetStringFn } from "../../types/getStringFn";

interface FormTextFieldProps extends Omit<TextFieldProps, "error" | "helperText"> {
    getString: GetStringFn;
    fieldError?: FieldError;
    maxLength?: number;
    hint?: ReactNode;
}

export const FormTextField = forwardRef<HTMLDivElement, FormTextFieldProps>(function FormTextField(
    { getString, fieldError, maxLength, hint, slotProps, ...rest },
    ref,
) {
    const message = fieldError?.message;
    return (
        <TextField
            {...rest}
            ref={ref}
            fullWidth
            slotProps={maxLength ? { htmlInput: { maxLength }, ...slotProps } : slotProps}
            error={!!fieldError}
            helperText={(message && (getString(message) || message)) || hint}
        />
    );
});

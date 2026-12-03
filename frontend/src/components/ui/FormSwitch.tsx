import type { ReactNode } from "react";
import { Controller, type Control, type FieldPath, type FieldValues } from "react-hook-form";
import { FormControlLabel, Switch } from "@mui/material";

interface FormSwitchProps<T extends FieldValues> {
    name: FieldPath<T>;
    control: Control<T>;
    label: ReactNode;
    disabled?: boolean;
}

export function FormSwitch<T extends FieldValues>({ name, control, label, disabled }: FormSwitchProps<T>) {
    return (
        <Controller
            name={name}
            control={control}
            render={({ field }) => (
                <FormControlLabel
                    control={
                        <Switch
                            checked={!!field.value}
                            onChange={(_, checked) => field.onChange(checked)}
                            disabled={disabled}
                        />
                    }
                    label={label}
                />
            )}
        />
    );
}

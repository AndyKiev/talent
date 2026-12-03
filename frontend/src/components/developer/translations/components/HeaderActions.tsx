import React from "react";
import { Button, Tooltip, Stack, TextField, FormControlLabel, Switch, InputAdornment } from "@mui/material";
import { Add as AddIcon, Search as SearchIcon } from "@mui/icons-material";
import useString from "../../../../hooks/useString.ts";

interface HeaderActionsProps {
    searchText: string;
    onSearchChange: (value: string) => void;
    onAddClick: () => void;
    exactSearch: boolean; // Add this prop
    onExactSearchChange: (value: boolean) => void; // Add this prop
}

export const HeaderActions: React.FC<HeaderActionsProps> = ({
    searchText,
    onSearchChange,
    onAddClick,
    exactSearch,
    onExactSearchChange,
}) => {
    const getString = useString();

    return (
        <Stack direction="column" spacing={2} sx={{ mb: 3 }}>
            <Stack direction="row" spacing={2} alignItems="center">
                <TextField
                    placeholder={getString("searchTranslations")}
                    value={searchText}
                    onChange={(e) => onSearchChange(e.target.value)}
                    size="small"
                    sx={{ minWidth: 300 }}
                    slotProps={{
                        input: {
                            startAdornment: (
                                <InputAdornment position="start">
                                    <SearchIcon />
                                </InputAdornment>
                            ),
                            endAdornment: (
                                <InputAdornment position="end">
                                    <Tooltip
                                        title={
                                            exactSearch
                                                ? getString("tooltipExactSearch")
                                                : getString("tooltipContainsSearch")
                                        }
                                    >
                                        <FormControlLabel
                                            control={
                                                <Switch
                                                    size="small"
                                                    checked={exactSearch}
                                                    onChange={(e) => onExactSearchChange(e.target.checked)}
                                                />
                                            }
                                            label={exactSearch ? getString("exact") : getString("contains")}
                                            sx={{ m: 0 }}
                                        />
                                    </Tooltip>
                                </InputAdornment>
                            ),
                        },
                    }}
                />

                <Button variant="contained" startIcon={<AddIcon />} onClick={onAddClick}>
                    {getString("addTranslation")}
                </Button>
            </Stack>
        </Stack>
    );
};

import { Box, Stack, Typography } from "@mui/material";
import { ReorderableList } from "../ReorderableList";
import { useTheme } from "../../theme/useTheme";
import type { GetStringFn } from "../../../types/getStringFn";
import { EvaluationSection, sectionLabel, sectionMeta, sectionsFromIds } from "./sectionOrder";

interface Props {
    order: EvaluationSection[];
    onChange: (order: EvaluationSection[]) => void;
    getString: GetStringFn;
}

export function SectionOrderEditor({ order, onChange, getString }: Props) {
    const { t } = useTheme();

    return (
        <Box
            sx={{
                mb: 3,
                p: 2.5,
                border: `1px solid ${t.borderLight}`,
                borderRadius: "12px",
                background: t.cardBg,
            }}
        >
            <Stack spacing={0.5} sx={{ mb: 2 }}>
                <Typography fontWeight={700} color={t.text}>
                    {getString("sectionOrderTitle")}
                </Typography>
                <Typography variant="body2" color={t.textSecondary}>
                    {getString("sectionOrderHint")}
                </Typography>
            </Stack>

            <ReorderableList
                key={order.join(",")}
                rows={order}
                getRowId={(section) => sectionMeta(section).id}
                getString={getString}
                positionLabel={(index) => String(index + 1)}
                renderRow={(section) => (
                    <Typography fontSize={14} fontWeight={600} color={t.text}>
                        {sectionLabel(getString, section)}
                    </Typography>
                )}
                onReorder={(orderedIds) => onChange(sectionsFromIds(orderedIds))}
            />
        </Box>
    );
}

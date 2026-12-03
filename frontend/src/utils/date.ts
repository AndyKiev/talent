import dayjs from "dayjs";
import { DATE_FORMAT } from "./eNums";

export const formatDate = (iso: string | null): string => (iso ? dayjs(iso).format(DATE_FORMAT) : "-");

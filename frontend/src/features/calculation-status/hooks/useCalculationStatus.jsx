import { useEffect, useState, useRef } from "react";
import * as useCalculationStatusApi from "@/features/calculation-status/api/calculation-status.api"

export function useCalculationStatus(component) {
    const [calculationStatus, setCalculationStatus] = useState({'is_calculating' : false, 'last_calculated' : null});

    async function getCalculationStatus() {
        try {
            const response = await useCalculationStatusApi.fetchCalculationStatus(component)
            console.log(response);

            // extract the relevant fields
            const { is_calculating, last_calculated } = response;
            setCalculationStatus({is_calculating , last_calculated})
        } catch (err) {
            console.error("Failed to fetch calculation status:", err);
        }
    }

    return { calculationStatus, getCalculationStatus };
}

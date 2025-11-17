
import { API_BASE_URL } from "@/config";
import { http } from "@/app/lib/http"; 

export const fetchCalculationStatus = async (component) => {
    try {
        
        const response = await http.get(
            `/calculation-status/status/${component}`
        );
        

        const data = response.data;
        return data;

    } catch (error) {
        const message = error?.response?.data?.detail || 'Failed to get calculation status';
        console.log('Error when fetching calculation status')
    }
}

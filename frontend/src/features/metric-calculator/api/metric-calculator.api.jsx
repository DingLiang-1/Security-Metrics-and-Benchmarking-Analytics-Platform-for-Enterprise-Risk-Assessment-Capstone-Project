import { http } from "@/app/lib/http"; 

// Fetches data for graph
export async function fetchMetricComparison(metric) {
  const { data } = await http.get("/metric-calculator/compare", {
    params: { metric }, 
  });
  return data;
}

// Fetches data from backend for company's metric vs industry average for latest month
export async function fetchPeerComparison() {
  const { data } = await http.get("/metric-calculator/peer-table"); 
  return data;
}

// Fetches all metric information from the backend
export async function fetchMetricInfo() {
  const { data } = await http.get("/metric-calculator/metric-info");
  return data.metric_info;
}
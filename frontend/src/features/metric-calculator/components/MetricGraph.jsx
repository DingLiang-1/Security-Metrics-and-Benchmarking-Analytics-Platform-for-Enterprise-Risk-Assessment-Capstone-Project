"use client";
import { useState, useEffect } from "react";
import { Card, Select, Typography, Spin, Space, Tooltip as AntdTooltip, Empty } from "antd";
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Legend, ResponsiveContainer, ReferenceLine, Brush, Tooltip } from "recharts";
import { fetchMetricInfo, fetchMetricComparison } from "../api/metric-calculator.api";
import { theme } from "@/theme/themeConfig";

import CalculationStatus from "@/features/calculation-status/components/CalculationStatus";

const { Text } = Typography;

export default function MetricGraph() {
    const [metricInfo, setMetricInfo] = useState({});
    const [metric, setMetric] = useState(null);
    const [range, setRange] = useState("1y");
    const [data, setData] = useState({});
    const [loading, setLoading] = useState(false);
    const [hasData, setHasData] = useState(false);
    const [dataLoaded, setDataLoaded] = useState(false);


    // trigger fetching of new data after file upload
    const [fetchNewCalculation, setFetchNewCalculation] = useState(false);

    // ---- Load metric definitions ----
    useEffect(() => {
        async function loadMetricInfo() {
            setLoading(true);
            try {
                const infoRes = await fetchMetricInfo();
                const info = infoRes.metric_info || infoRes;
                setMetricInfo(info);

                const firstMetric = Object.keys(info)[0];
                setMetric(firstMetric);
            } catch (err) {
                console.error("Failed to load metric info:", err);
            } finally {
                setLoading(false);
            }
        }
        loadMetricInfo();
    }, []); 

    
    // ---- Fetch metric data ----
    useEffect(() => {
        if (!metric) return;

        async function loadData() {
            setLoading(true);
            setDataLoaded(false);
            try {
                const res = await fetchMetricComparison(metric);
                if (!res || !res.series) {
                    setHasData(false);
                    setData({});
                } else {
                    const hasAllData =
                        Array.isArray(res.series.company_historical) && res.series.company_historical.length > 0 &&
                        Array.isArray(res.series.company_forecast) && res.series.company_forecast.length > 0 &&
                        Array.isArray(res.series.industry_historical) && res.series.industry_historical.length > 0 &&
                        Array.isArray(res.series.industry_forecast) && res.series.industry_forecast.length > 0;
                    setHasData(hasAllData);
                    setData(res.series);
                }
            } catch (err) {
                console.error("Error fetching metric comparison:", err);
                setHasData(false);
                setData({});
            } finally {
                setLoading(false);
                setDataLoaded(true);
            }
        }

        loadData();
    }, [metric, fetchNewCalculation]); // fetchNewCalculation will be used to trigger the the fetching of new data, it serves as a flag, the actual value does not matter.


    // ---- Range Filtering ----
    const months = range === "1y" ? 12 : range === "2y" ? 24 : Infinity;

    function filterByRange(arr, months) {
        if (!Array.isArray(arr) || arr.length === 0) return [];
        const latestDate = new Date(arr[arr.length - 1].Date);
        const cutoff = new Date(latestDate);
        cutoff.setMonth(cutoff.getMonth() - months + 1);
        return arr.filter((d) => new Date(d.Date) >= cutoff);
    }

    // Apply range filter (company defines window)
    let companyFilteredHist =
        range === "all" ? data.company_historical : filterByRange(data.company_historical, months);
    let companyFilteredForecast =
        range === "all" ? data.company_forecast : filterByRange(data.company_forecast, months);

    // If there is company data, determine earliest visible company date
    let companyEarliestDate = null;
    if (companyFilteredHist?.length > 0) {
        companyEarliestDate = new Date(companyFilteredHist[0].Date);
    }

    // Filter industry data so it starts from the same earliest company date
    function alignIndustryData(arr) {
        if (!Array.isArray(arr) || arr.length === 0) return [];
        if (!companyEarliestDate) return arr; // if no company data, return as is
        return arr.filter((d) => new Date(d.Date) >= companyEarliestDate);
    }

    const filteredData = {
        company_historical: companyFilteredHist,
        company_forecast: companyFilteredForecast,
        industry_historical: alignIndustryData(data.industry_historical),
        industry_forecast: alignIndustryData(data.industry_forecast),
    };


    // ---- Combined X-axis range ----
    const allDates = [
        ...(filteredData.company_historical || []).map((d) => d.Date),
        ...(filteredData.industry_historical || []).map((d) => d.Date),
        ...(filteredData.company_forecast || []).map((d) => d.Date),
        ...(filteredData.industry_forecast || []).map((d) => d.Date),
    ];
    const sortedDates = Array.from(new Set(allDates)).sort();

    // ---- Metric definition ----
    const currentDefinition = metricInfo[metric]?.definition;

    // ---- Custom Legend ----
    const CustomLegend = ({ payload }) => {
        if (!payload) return null;

        const lineStyles = {
            "Company Historical": { color: "#1677FF", dash: "solid" },
            "Industry Avg Historical": { color: "#52C41A", dash: "solid" },
            "Company Forecast": { color: "#1677FF", dash: "5 5" },
            "Industry Avg Forecast": { color: "#52C41A", dash: "5 5" },
        };

        const legendOrder = Object.keys(lineStyles);
        const orderedPayload = [...payload].sort(
            (a, b) => legendOrder.indexOf(a.value) - legendOrder.indexOf(b.value)
        );

        return (
            <div
                style={{
                    display: "flex",
                    flexWrap: "wrap",
                    justifyContent: "center",
                    gap: "18px",
                    marginTop: 10,
                }}
            >
                {orderedPayload.map((entry) => {
                    const style = lineStyles[entry.value] || {};
                    return (
                        <div
                            key={entry.value}
                            style={{
                                display: "flex",
                                alignItems: "center",
                                gap: 6,
                                fontSize: 13,
                                color: "#444",
                            }}
                        >
                            <div
                                style={{
                                    width: 26,
                                    height: 0,
                                    borderTop:
                                        style.dash === "5 5"
                                            ? `2px dashed ${style.color}`
                                            : `2px solid ${style.color}`,
                                }}
                            ></div>
                            <span>{entry.value}</span>
                        </div>
                    );
                })}
            </div>
        );
    };

    // Data to be passed into the chart
    const chartData = sortedDates.map((date) => {
        const companyHist = filteredData.company_historical?.find((d) => d.Date === date);
        const industryHist = filteredData.industry_historical?.find((d) => d.Date === date);
        const companyFcst = filteredData.company_forecast?.find((d) => d.Date === date);
        const industryFcst = filteredData.industry_forecast?.find((d) => d.Date === date);

        return {
            Date: date,
            company_historical: companyHist?.Value ?? null,
            industry_historical: industryHist?.Value ?? null,
            company_forecast: companyFcst?.Forecast ?? null,
            industry_forecast: industryFcst?.Forecast ?? null,
        };
    });


    // ---- Dynamic Graph Y-Axis Range ----
    function getYAxisDomain(metricKey, chartData) {
        if (!Array.isArray(chartData) || chartData.length === 0) return ["auto", "auto"];

        const values = [
            ...chartData.map((d) => d.company_historical),
            ...chartData.map((d) => d.company_forecast),
            ...chartData.map((d) => d.industry_historical),
            ...chartData.map((d) => d.industry_forecast),
        ].filter((v) => v !== null && !isNaN(v));

        if (values.length === 0) return ["auto", "auto"];

        const min = Math.min(...values);
        const max = Math.max(...values);
        const range = max - min;

        // Round to nearest step (10 by default) - appropriate values on axes
        const roundToStep = (value, step = 10, direction = "nearest") => {
            if (direction === "up") return Math.ceil(value / step) * step;
            if (direction === "down") return Math.floor(value / step) * step;
            return Math.round(value / step) * step;
        };

        // Percentage metrics: likely to cluster within small area --> zoom in on that section of graph
        if (metricKey.includes("pct") || metricKey.includes("rate")) {
            if (range < 20) {
                const lowerBound = Math.max(0, roundToStep(min - 5, 5, "down"));
                const upperBound = Math.min(100, roundToStep(max + 5, 5, "up"));
                return [lowerBound, upperBound];
            }
            return [0, 100];
        }

        // All other metrics (time-based, counts, etc.) 
        const padding = range * 0.1 || 5;
        const lower = Math.max(0, roundToStep(min - padding, 5, "down"));
        const upper = roundToStep(max + padding, 5, "up");

        return [0, upper];
    }





    // ---- Render ----
    return (
        <Card
            title={
                <div style={{ display: "flex", flexDirection: "column", alignItems: "flex-start", justifyContent: "center", gap: 1, padding : '5px 0px' }}>
                    <Text strong style={{ fontSize: 16, color: theme.token.colorDefault }}>
                        Security Metrics Trend and Forecast: Company vs Industry Average
                    </Text>
                    <CalculationStatus component="metric" setFetchNewCalculation = {setFetchNewCalculation}/>
                </div>
            }
            style={{
                borderRadius: "1rem",
                background: theme.token.colorBgContainer,
            }}
            loading={loading}
        >
            {/* Header */}
            <div className="flex items-center justify-between mb-4 flex-wrap gap-3">
                <Space wrap style={{ position: "relative", zIndex: 1 }}>
                    {/* Metric selector */}
                    <div style={{ display: "flex", flexDirection: "column" }}>
                        <Text strong style={{ marginBottom: 4, fontSize: 13, color: "#555" }}>
                            Metric
                        </Text>
                        <AntdTooltip title={currentDefinition} placement="top">
                            <Select
                                value={metric}
                                style={{ width: 300, zIndex: 2 }}
                                onChange={(value) => setMetric(value)}
                                options={Object.entries(metricInfo).map(([key, m]) => ({
                                    label: m.label,
                                    value: key,
                                }))}
                                getPopupContainer={(triggerNode) => triggerNode.parentNode}
                            />
                        </AntdTooltip>
                    </div>

                    {/* Range selector */}
                    <div style={{ display: "flex", flexDirection: "column" }}>
                        <Text strong style={{ marginBottom: 4, fontSize: 13 }}>
                            Range
                        </Text>
                        <Select
                            value={range}
                            style={{ width: 120, zIndex: 2 }}
                            onChange={(value) => setRange(value)}
                            options={[
                                { label: "Last 1Y", value: "1y" },
                                { label: "Last 2Y", value: "2y" },
                                { label: "All", value: "all" },
                            ]}
                            getPopupContainer={(triggerNode) => triggerNode.parentNode}
                        />
                    </div>
                </Space>
            </div>

            {/* Main Chart */}
            {!loading && dataLoaded && (
                hasData ? (
                    <div style={{ position: "relative", width: "100%", height: 440 }}>
                        <ResponsiveContainer width="100%" height="100%">
                            <LineChart data={chartData} margin={{ top: 10, right: 20, bottom: 10, left: 0 }}>
                                <CartesianGrid strokeDasharray="3 3" stroke="#e5e5e5" />
                                <XAxis
                                    dataKey="Date"
                                    type="category"
                                    allowDuplicatedCategory={false}
                                    domain={["dataMin", "dataMax"]}
                                    stroke="#555"
                                    tick={{ fontSize: 12 }}
                                    tickFormatter={(date) =>
                                        new Date(date).toLocaleDateString("en-SG", {
                                            month: "short",
                                            year: "2-digit",
                                        })
                                    }
                                />
                                <YAxis stroke="#555" tick={{ fontSize: 12 }} domain={getYAxisDomain(metric, chartData)} />
                                <Tooltip
                                    cursor={{ strokeDasharray: "3 3", stroke: "#aaa" }}
                                    formatter={(val, name) => [
                                        val?.toLocaleString(undefined, {
                                            maximumFractionDigits: 2,
                                        }) ?? val,
                                        name,
                                    ]}
                                    contentStyle={{
                                        background: theme.token.colorBgContainer,
                                        border: "1px solid #ccc",
                                        borderRadius: "8px",
                                    }}
                                />
                                <Legend content={<CustomLegend />} />
                                <ReferenceLine y={0} stroke={theme.token.colorDefault} />

                                {/*Historical Data*/}
                                <Line
                                    type="monotone"
                                    dataKey="industry_historical"
                                    name="Industry Avg Historical"
                                    stroke="#52C41A"
                                    strokeWidth={2}
                                    dot={false}
                                />

                                <Line
                                    type="monotone"
                                    dataKey="company_historical"
                                    name="Company Historical"
                                    stroke="#1677FF"
                                    strokeWidth={2}
                                    dot={false}
                                />

                                {/*Forecasted Data*/}
                                <Line
                                    type="monotone"
                                    dataKey="industry_forecast"
                                    name="Industry Avg Forecast"
                                    stroke="#52C41A"
                                    strokeDasharray="5 5"
                                    strokeWidth={2}
                                    dot={false}
                                />

                                <Line
                                    type="monotone"
                                    dataKey="company_forecast"
                                    name="Company Forecast"
                                    stroke="#1677FF"
                                    strokeDasharray="5 5"
                                    strokeWidth={2}
                                    dot={false}
                                />

                                <Brush dataKey="Date" height={25} stroke="#aaa" travellerWidth={10} />
                            </LineChart>
                        </ResponsiveContainer>
                    </div>
                ) : (
                    // Empty State
                    <div className="flex justify-center items-center h-64">
                        <Empty
                            image={Empty.PRESENTED_IMAGE_SIMPLE}
                            description={
                                <Text type="secondary" style={{ fontSize: 14 }}>
                                    No data available. Please upload metrics data.
                                    <br />
                                    If you just uploaded, please wait while forecasting is generated.
                                </Text>
                            }
                        />
                    </div>
                )
            )}
        </Card>
    );
}
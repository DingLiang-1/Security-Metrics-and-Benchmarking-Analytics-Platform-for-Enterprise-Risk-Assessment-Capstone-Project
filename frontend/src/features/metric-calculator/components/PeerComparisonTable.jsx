"use client";
import { useEffect, useState } from "react";
import { Card, Table, Button, Modal, Checkbox, Typography, Spin, Tag, Tooltip, Empty } from "antd";
import { SettingOutlined, ExportOutlined, ExclamationCircleOutlined, InfoCircleOutlined } from "@ant-design/icons";
import { fetchPeerComparison, fetchMetricInfo } from "../api/metric-calculator.api";
import { theme } from "@/theme/themeConfig";
import "./PeerComparisonTable.css";

import CalculationStatus from "@/features/calculation-status/components/CalculationStatus";

const { Text } = Typography;

export default function PeerComparisonTable() {
    const [data, setData] = useState([]);
    const [latestMonth, setLatestMonth] = useState(null);
    const [metricInfo, setMetricInfo] = useState({});
    const [selectedMetrics, setSelectedMetrics] = useState([]);
    const [loading, setLoading] = useState(false);
    const [hasIndustryData, setHasIndustryData] = useState(true);
    const [isSettingsOpen, setIsSettingsOpen] = useState(false);
    const [isExpandedOpen, setIsExpandedOpen] = useState(false);
    const [dataLoaded, setDataLoaded] = useState(false);

    // trigger fetching of new data after file upload
    const [fetchNewCalculation, setFetchNewCalculation] = useState(false);


    // -- Load metric info
    useEffect(() => {
        async function loadMetricInfo() {
            try {
                const info = await fetchMetricInfo();
                setMetricInfo(info);
                const labels = Object.values(info).map((m) => m.label);
                setSelectedMetrics(labels.slice(0, 3)); // show first 3 by default
            } catch (err) {
                console.error("Error loading metric info:", err);
            }
        }
        loadMetricInfo();
    }, [fetchNewCalculation]);

    // -- Fetch peer comparison data
    useEffect(() => {
        async function loadPeerComparison() {
            setLoading(true);
            setDataLoaded(false);
            try {
                const res = await fetchPeerComparison();
                if (!res || !res.peers || res.peers.length === 0) {
                    setData([]);
                    setHasIndustryData(false);
                    setLatestMonth(null);
                    return;
                }
                setData(res.peers);
                setLatestMonth(res.latest_month);
                const hasIndustry = res.peers.some((p) => p.industry_avg !== null);
                setHasIndustryData(hasIndustry);
            } catch (err) {
                console.error("Error fetching peer comparison:", err);
                setData([]);
                setHasIndustryData(false);
            } finally {
                setLoading(false);
                setDataLoaded(true);
            }
        }
        loadPeerComparison();
    }, [fetchNewCalculation]);

    // Filter selected metrics for compact table
    const filteredData = data.filter((m) =>
        selectedMetrics.includes(m.metric_label)
    );

    // Compact table columns
    const columns = [
        {
            title: "Metric",
            dataIndex: "metric_label",
            key: "metric_label",
            className: "metricCol",        // allow wrapping
            onCell: () => ({
                style: {
                    whiteSpace: "normal",     // allow multi-line
                    wordBreak: "break-word",  // break long words/brackets
                },
            }),
            render: (text) => <Text strong>{text}</Text>,
        },
        {
            title: (
                <Tooltip title="Your company's latest metric value" placement="top">
                    <span style={{ cursor: "help" }}>Company</span>
                </Tooltip>
            ),
            dataIndex: "company_value",
            key: "company_value",
            align: "center",
            onCell: () => ({ style: { whiteSpace: "nowrap", width: "1%" } }), // <- compact, fluid
            render: (val) =>
                val !== null && val !== undefined ? val.toFixed(2) : "—",
        },
        {
            title: (
                <Tooltip title="Industry average for this month" placement="top">
                    <span style={{ cursor: "help" }}>Industry Avg</span>
                </Tooltip>
            ),
            dataIndex: "industry_avg",
            key: "industry_avg",
            align: "center",
            onCell: () => ({ style: { whiteSpace: "nowrap", width: "1%" } }),
            render: (val) =>
                val !== null && val !== undefined ? (
                    val.toFixed(2)
                ) : (
                    <Tooltip title="No industry average data available">
                        <span>-</span>
                    </Tooltip>
                ),
        },
    ];
    // Handle toggling selected metrics
    const handleMetricToggle = (metricLabel) => {
        if (selectedMetrics.includes(metricLabel)) {
            setSelectedMetrics(selectedMetrics.filter((m) => m !== metricLabel));
        } else if (selectedMetrics.length < 3) {
            setSelectedMetrics([...selectedMetrics, metricLabel]);
        }
    };

    // Expanded table columns (adds Status + Definition)
    const expandedColumns = [
        ...columns,
        {
            title: "Status",
            key: "status",
            align: "center",
            render: (_, record) => {
                if (record.status === "no_industry")
                    return (
                        <Tooltip title="No industry average data available">
                            <span>-</span>
                        </Tooltip>
                    );
                if (record.status === "above")
                    return (
                        <Tooltip title="Above Industry Average">
                            <span style={{ fontSize: 18 }}>🟢</span>
                        </Tooltip>
                    );
                if (record.status === "below")
                    return (
                        <Tooltip title="Below Industry Average">
                            <span style={{ fontSize: 18 }}>🔴</span>
                        </Tooltip>
                    );
                return (
                    <Tooltip title="Near Industry Average">
                        <span style={{ fontSize: 18 }}>⚪</span>
                    </Tooltip>
                );
            },
        },
        {
            title: "Definition",
            key: "Definition",
            render: (_, record) => (
                <Text>
                    {Object.values(metricInfo).find(
                        (i) => i.label === record.metric_label
                    )?.definition || ""}
                </Text>
            ),
        },
    ];

    // Warning message for missing industry data
    const NoIndustryDataNotice = () => (
        <div
            style={{
                marginTop: 12,
                textAlign: "left",
                background: "#fffbe6",
                border: "1px solid #ffe58f",
                borderRadius: 8,
                padding: "8px 12px",
                color: theme.token.colorDefault,
                fontSize: 13,
                display: "flex",
                alignItems: "center",
                gap: 8,
            }}
        >
            <ExclamationCircleOutlined
                style={{ color: theme.token.colorWarning, fontSize: 16 }}
            />
            <span>
                <strong>Note:</strong> Industry average data could not be generated for
                some metrics because data from other companies is not yet available.
            </span>
        </div>
    );

    <Table
        rowKey="metric_key"
        dataSource={filteredData}
        columns={columns}
        pagination={false}
        bordered
        size="small"
        // className="peerTable"
        tableLayout="fixed" // respect container width
        scroll={{ x: "100%" }} // graceful fallback on tiny screens
    />

    return (
        <Card
            style={{ borderRadius: "1rem", background: "#fff", }}
            title={
                <div style={{ display: "flex", flexDirection: "column", alignItems: "flex-start", gap: 1, justifyContent: "center", gap: 1, padding: '5px 0px' }}>
                    <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                        <span style={{ whiteSpace: "normal", wordBreak: "break-word" }}>Latest Month Security Metrics: Company vs Industry Average</span>
                        <Tooltip title="View detailed comparison">
                            <Button type="text" shape="circle" icon={<ExportOutlined />} onClick={() => setIsExpandedOpen(true)} />
                        </Tooltip>
                        <Tooltip title="Customise displayed metrics">
                            <Button type="text" shape="circle" icon={<SettingOutlined />} onClick={() => setIsSettingsOpen(true)} />
                        </Tooltip>
                    </div>
                    <CalculationStatus component="metric" setFetchNewCalculation = {setFetchNewCalculation}/>
                </div>
            }
            loading={loading}
        >   
            {!loading && dataLoaded && (
                filteredData.length > 0 ? (
                    <>
                        {latestMonth && (
                            <div style={{ marginBottom: 12 }}>
                                <Text style={{ fontSize: 15, color: "#111" }}>
                                    Based on metrics for{" "}
                                    <Text strong style={{ fontSize: 15 }}>
                                        {new Date(latestMonth + "-01").toLocaleString("en-US", {
                                            month: "short",
                                            year: "numeric",
                                        })}
                                    </Text>
                                </Text>
                            </div>
                        )}

                        <Table
                            rowKey="metric_key"
                            dataSource={filteredData}
                            columns={columns}
                            pagination={false}
                            bordered
                            size="small"
                        />

                        {!hasIndustryData && <NoIndustryDataNotice />}
                    </>
                ) : (
                    <div
                        style={{
                            display: "flex",
                            justifyContent: "center",
                            alignItems: "center",
                            height: "250px",
                            width: "100%",
                        }}
                    >
                        <Empty
                            image={Empty.PRESENTED_IMAGE_SIMPLE}
                            description={
                                <div style={{ marginTop: 8 }}>
                                    No data available. Please upload metrics data.
                                </div>
                            }
                        />
                    </div>
                )
            )}

            {/* Settings Modal */}
            <Modal
                title="Customise Displayed Metrics"
                open={isSettingsOpen}
                onCancel={() => setIsSettingsOpen(false)}
                footer={<Button onClick={() => setIsSettingsOpen(false)}>Done</Button>}
            >
                <p className="mb-2 text-gray-500 text-sm">
                    Select up to <b>3</b> metrics to display:
                </p>

                <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
                    {Object.values(metricInfo).map((m) => (
                        <Checkbox
                            key={m.label}
                            checked={selectedMetrics.includes(m.label)}
                            onChange={() => handleMetricToggle(m.label)}
                            disabled={
                                !selectedMetrics.includes(m.label) && selectedMetrics.length >= 3
                            }
                        >
                            {m.label}
                        </Checkbox>
                    ))}
                </div>

                {selectedMetrics.length >= 3 && (
                    <Tag color="red" style={{ marginTop: 10 }}>
                        You can only select up to 3 metrics.
                    </Tag>
                )}
            </Modal>

            {/* Expanded Modal */}
            <Modal
                title="Detailed Industry Comparison"
                open={isExpandedOpen}
                onCancel={() => setIsExpandedOpen(false)}
                footer={null}
                width="80%"
                centered
                styles={{ body: { maxHeight: "82vh", overflowY: "auto" } }}
            >
                <Table
                    rowKey="metric_key"
                    dataSource={data}
                    columns={expandedColumns}
                    bordered
                    pagination={false}
                    size="small"
                />

                {!hasIndustryData && <NoIndustryDataNotice />}

                <div style={{ marginTop: 12, textAlign: "right" }}>
                    <Text style={{ fontSize: 12 }}>
                        🟢 Above Avg &nbsp; 🔴 Below Avg &nbsp; ⚪ Near Avg
                    </Text>
                </div>
            </Modal>
        </Card>
    );
}

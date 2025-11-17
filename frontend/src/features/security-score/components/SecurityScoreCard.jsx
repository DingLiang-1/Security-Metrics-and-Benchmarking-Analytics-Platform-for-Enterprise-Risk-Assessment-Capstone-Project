"use client";
import { useEffect, useMemo, useState } from "react";
import {
    Card, Statistic, Tag, Typography, Skeleton, Alert, Tooltip,
    Button, Modal, Progress, Divider, Form, InputNumber, Space, message, Empty
} from "antd";
import {
    ArrowUpOutlined, ArrowDownOutlined, LineChartOutlined,
    PieChartOutlined, InfoCircleOutlined, ReloadOutlined
} from "@ant-design/icons";
import {
    LineChart, Line, XAxis, YAxis, CartesianGrid,
    Tooltip as ReTooltip, ResponsiveContainer
} from "recharts";
import { http } from "@/app/lib/http";

const { Text } = Typography;

import CalculationStatus from "@/features/calculation-status/components/CalculationStatus";


const barColor = (v) => {
    if (v >= 80) return "#7BD3AA";  // Good
    if (v >= 60) return "#F5C46B";  // Fair
    return "#E48888";               // Poor
};

const isNotFound = (e) => e?.response?.status === 404;

function gradeFor(score) {
  if (score >= 80) {
    return {
      grade: "A",
      text: "Excellent: Resilience performance is at or above peak levels compared to previous months. Preventive, detection, and recovery processes are operating optimally, with minimal disruption risk.",
      color: "green",
    };
  }
  if (score >= 60) {
    return {
      grade: "B",
      text: "Strong: Consistently strong performance. Core resilience functions remain effective, though some areas show slight dips from prior best performance or temporary process gaps.",
      color: "blue",
    };
  }
  if (score >= 50) {
    return {
      grade: "C",
      text: "Moderate: Overall resilience remains stable but below historical highs. Certain objectives (e.g., recovery or awareness) may require renewed attention to return to optimal levels.",
      color: "gold",
    };
  }
  if (score >= 30) {
    return {
      grade: "D",
      text: "Developing: Noticeable decline compared to past performance. Incident response or preventive controls may be lagging, indicating a need for focused reinforcement or retraining.",
      color: "orange",
    };
  }
  return {
    grade: "F",
    text: "Significant Deviation: Current posture is substantially below historical norms. Represents a temporary drop in resilience that should be investigated and addressed to restore prior performance levels.",
    color: "red",
  };
}


function formatMonthLabel(ym) {
    if (!ym) return "";
    const [y, m] = ym.split("-").map(Number);
    const d = new Date(Date.UTC(y, (m || 1) - 1, 1));
    return d.toLocaleString("en-US", { month: "short", year: "numeric", timeZone: "UTC" });
}

function pctChange(current, prev) {
    if (prev === undefined || prev === null) return null;
    if (current === undefined || current === null) return null;
    if (prev === 0) return current === 0 ? 0 : Infinity;
    return ((current - prev) / prev) * 100;
}

function NoDataEmpty({ title = "No data", desc = "Upload metrics to compute your security posture score.", children }) {
    return (
        <div style={{ padding: 8 }}>
            <Empty
                image={Empty.PRESENTED_IMAGE_SIMPLE}
                description={
                    <div>
                        <div style={{ fontWeight: 600 }}>{title}</div>
                        <div style={{ color: "#666" }}>{desc}</div>
                    </div>
                }
            >
                {children}
            </Empty>
        </div>
    );
}

// --- API (server infers user from JWT) ---
async function fetchSecurityScore() {
    try {
        const { data } = await http.get("/security-score/for-user");
        return data;
    } catch (e) {
        if (isNotFound(e)) return { data: {} }; // “no data yet”
        throw e;
    }
}

async function fetchSecurityBreakdown() {
    try {
        const { data } = await http.get("/security-score/breakdown");
        return data;
    } catch (e) {
        if (isNotFound(e)) return { components: null }; // “no breakdown yet”
        throw e;
    }
}

async function saveWeights(weights) {
    const { data } = await http.put("/security-score/weights", { weights });
    return data;
}

const normalizeIso = (v) => {
    if (!v) return null;
    let s = String(v).trim();
    if (/^\d{4}-\d{2}-\d{2}T/.test(s) && !(/[zZ]$/.test(s) || /[+-]\d{2}:\d{2}$/.test(s))) {
        s += "Z";
    }
    s = s.replace(/(\.\d{3})\d+/, "$1");
    return s;
};

const toDate = (v) => {
    const s = normalizeIso(v);
    if (!s) return null;
    const d = new Date(s);
    return isNaN(d.getTime()) ? null : d;
};

const SG_FMT = new Intl.DateTimeFormat("en-SG", {
    dateStyle: "short",
    timeStyle: "medium",
    timeZone: "Asia/Singapore",
});

const sumsTo1 = (ws) => {
    const total = Object.values(ws).reduce((a, b) => a + (Number(b) || 0), 0);
    return Math.abs(total - 1) < 1e-6;
};

export default function SecurityScoreCard() {
    const [state, setState] = useState({ loading: true, error: null, doc: null });

    const [msgApi, contextHolder] = message.useMessage();

    const openWeights = () => {
        setFormulasOpen(false);   // hide info modal
        setWeightsOpen(true);     // show weights modal
    };

    // trigger fetching of new data after file upload
    const [fetchNewCalculation, setFetchNewCalculation] = useState(false);

    // Trend
    const [trendOpen, setTrendOpen] = useState(false);

    // Breakdown
    const [breakdownOpen, setBreakdownOpen] = useState(false);
    const [breakdown, setBreakdown] = useState(null);
    const [breakdownLoading, setBreakdownLoading] = useState(false);
    const [breakdownError, setBreakdownError] = useState(null);

    // Formulas + Weights
    const [formulasOpen, setFormulasOpen] = useState(false);
    const [weightsOpen, setWeightsOpen] = useState(false);
    const [weightsSaving, setWeightsSaving] = useState(false);
    const [weightsError, setWeightsError] = useState(null);
    const [draftWeights, setDraftWeights] = useState({
        prevent: 0.2, prepare: 0.1, continue: 0.2, constrain: 0.2, recover: 0.2, understand: 0.1,
    });

    // Refresh
    const [refreshing, setRefreshing] = useState(false);

    // load
    useEffect(() => {
        let cancelled = false;
        (async () => {
            try {
                setState((s) => ({ ...s, loading: true, error: null }));
                const doc = await fetchSecurityScore();
                if (!cancelled) {
                    setState({ loading: false, error: null, doc });
                    const w = doc?.weights_used;
                    if (w && typeof w === "object") {
                        setDraftWeights({
                            prevent: Number(w.prevent ?? 0.2),
                            prepare: Number(w.prepare ?? 0.1),
                            continue: Number(w.continue ?? 0.2),
                            constrain: Number(w.constrain ?? 0.2),
                            recover: Number(w.recover ?? 0.2),
                            understand: Number(w.understand ?? 0.1),
                        });
                    }
                }
            } catch (e) {
                if (!cancelled) {
                    if (isNotFound(e)) {
                        setState({ loading: false, error: null, doc: { data: {} } });
                    } else {
                        setState({ loading: false, error: String(e), doc: null });
                    }
                }
            }
        })();
        return () => { cancelled = true; };
    }, [fetchNewCalculation]);

    const weightsUpdatedDate = useMemo(() => toDate(state.doc?.weights_updated_date), [state.doc]);

    const {
        latestMonth, latestScore, prevMonth, prevScore, latestLabel, last12
    } = useMemo(() => {
        const data = (state.doc?.data || {});
        const months = Object.keys(data).filter(Boolean).sort();
        const latestMonth = months[months.length - 1];
        const prevMonth = months.length > 1 ? months[months.length - 2] : undefined;
        const latestScore = latestMonth ? Number(data[latestMonth]) : undefined;
        const prevScore = prevMonth ? Number(data[prevMonth]) : undefined;

        const last12 = months.slice(-12).map((m) => ({
            month: m,
            label: formatMonthLabel(m),
            score: Number(data[m]),
        }));

        return { latestMonth, latestScore, prevMonth, prevScore, latestLabel: formatMonthLabel(latestMonth), last12 };
    }, [state.doc]);

    const showAll = latestScore != null;

    const gradeInfo = latestScore != null ? gradeFor(latestScore) : null;

    const refresh = async () => {
        try {
            setRefreshing(true);
            const doc = await fetchSecurityScore();
            setState({ loading: false, error: null, doc });

            if (breakdownOpen) {
                setBreakdownLoading(true);
                try {
                    const b = await fetchSecurityBreakdown();
                    setBreakdown(b);
                } catch (e) {
                    if (isNotFound(e)) {
                        setBreakdown({ components: null });
                        setBreakdownError(null);
                    } else {
                        setBreakdown(null);
                        setBreakdownError(String(e));
                    }
                } finally {
                    setBreakdownLoading(false);
                }
            }

            msgApi.success({ content: "Refreshed.", duration: 1.5 });
        } catch (e) {
            if (isNotFound(e)) {
                setState({ loading: false, error: null, doc: { data: {} } });
                msgApi.info({ content: "No posture data yet.", duration: 2 });
            } else {
                setState((s) => ({ ...s, error: String(e) }));
                msgApi.error({ content: `Refresh failed: ${String(e)}`, duration: 3 });
            }
        } finally {
            setRefreshing(false);
        }
    };

    // Breakdown lazy-load
    const openBreakdown = async () => {
        setBreakdownOpen(true);
        if (!breakdown && !breakdownLoading) {
            try {
                setBreakdownLoading(true);
                setBreakdownError(null);
                const b = await fetchSecurityBreakdown();
                setBreakdown(b);
            } catch (e) {
                if (isNotFound(e)) {
                    setBreakdown({ components: null });
                    setBreakdownError(null);
                } else {
                    setBreakdown(null);
                    setBreakdownError(String(e));
                }
            } finally {
                setBreakdownLoading(false);
            }
        }
    };

    const ComponentRow = ({ label, value }) => {
        const raw = Number(value ?? 0);
        const percent = raw <= 1 ? raw * 100 : raw;
        const display = percent.toFixed(2);

        return (
            <div style={{ marginBottom: 10 }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline" }}>
                    <span style={{ fontSize: 12, color: "#555" }}>{label}</span>
                    <span style={{ fontSize: 12, fontWeight: 700 }}>{display}</span>
                </div>
                <Progress
                    percent={percent}
                    showInfo={false}
                    size={["default", 8]}
                    strokeColor={barColor(percent)}
                    style={{ marginTop: 6 }}
                    status={percent === 0 ? "normal" : undefined}
                />
            </div>
        );
    };

    const currentWeights = state.doc?.weights_used || {
        prevent: 0.2, prepare: 0.1, continue: 0.2, constrain: 0.2, recover: 0.2, understand: 0.1,
    };

    const totalDraft = Object.values(draftWeights).reduce((a, b) => a + (Number(b) || 0), 0);
    const draftValid = sumsTo1(draftWeights);

    const onSaveWeights = async () => {
        try {
            setWeightsSaving(true);
            setWeightsError(null);
            let w = { ...draftWeights };
            const total = Object.values(w).reduce((a, b) => a + b, 0);
            if (Math.abs(total - 1) > 1e-6) {
                w = Object.fromEntries(Object.entries(w).map(([k, v]) => [k, Number(v) / total]));
            }
            const updatedDoc = await saveWeights(w);
            setState((s) => ({ ...s, doc: updatedDoc?.doc || updatedDoc || s.doc }));
            setWeightsOpen(false);
            setFormulasOpen(true);

            msgApi.open({
                type: "success",
                duration: 6,
                content: (
                    <Space>
                        <span>Weights saved. Recompute complete — refresh to see the latest score.</span>
                        <Button type="link" onClick={refresh}>Refresh now</Button>
                    </Space>
                ),
            });
        } catch (e) {
            setWeightsError(String(e));
            msgApi.error({ content: `Failed to save weights: ${String(e)}`, duration: 4 });
        } finally {
            setWeightsSaving(false);
        }
    };

    return (
        <>
            {contextHolder}

            <Card
                styles={{
                    height: "100%",
                    borderRadius: 16,
                    body: { padding: 20 }
                }}
                title={
                    <div style={{ display: "flex", flexDirection: "column", alignItems: "flex-start", gap: 1, justifyContent: "center", gap: 1, padding : '5px 0px' }}>
                        <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                            <span>Posture Score</span>

                            {/* Info: formulas */}
                            <Tooltip title="How is this calculated?">
                                <Button
                                    type="text"
                                    shape="circle"
                                    icon={<InfoCircleOutlined />}
                                    aria-label="Show formulas"
                                    onClick={() => setFormulasOpen(true)}
                                />
                            </Tooltip>

                            {/* Trend */}
                            <Tooltip title="Open 12-month trend">
                                <Button
                                    type="text"
                                    shape="circle"
                                    icon={<LineChartOutlined />}
                                    aria-label="View 12-month trend"
                                    onClick={() => setTrendOpen(true)}
                                />
                            </Tooltip>

                            {/* Refresh */}
                            <Tooltip title="Refresh data">
                                <Button
                                    type="text"
                                    shape="circle"
                                    icon={<ReloadOutlined spin={refreshing} />}
                                    aria-label="Refresh data"
                                    onClick={refresh}
                                    disabled={state.loading || refreshing}
                                />
                            </Tooltip>
                        </div>
                        <CalculationStatus component="posture" setFetchNewCalculation = {setFetchNewCalculation}/>
                    </div>
                }
            >
                {state.loading ? (
                    <Skeleton active paragraph={{ rows: 3 }} />
                ) : state.error ? (
                    <Alert type="error" message="Failed to load security score" description={state.error} />
                ) : latestScore == null ? (
                    <NoDataEmpty />
                ) : (
                    <div style={{ display: "grid", gap: 12 }}>
                        {/* Score + Grade show as soon as a score exists */}
                        {showAll && (
                            <Statistic
                                title="Score (out of 100)"
                                value={Number(latestScore.toFixed(2))}
                                valueStyle={{ display: "flex", alignItems: "center", gap: 8 }}
                                suffix={(() => {
                                    const gi = latestScore != null ? gradeFor(latestScore) : null;
                                    return gi ? (
                                        <Tag
                                            color={gi.color}
                                            style={{ fontSize: 16, fontWeight: 700, padding: "2px 10px", borderRadius: 8, lineHeight: "20px", marginInlineStart: 4 }}
                                        >
                                            {gi.grade}
                                        </Tag>
                                    ) : null;
                                })()}
                            />
                        )}

                        {showAll && (
                            <Text type="secondary" style={{ fontSize: 12 }}>
                                Based on metrics for <b>{latestLabel}</b>
                            </Text>
                        )}

                        {showAll && gradeInfo && <Text style={{ color: "#666" }}>{gradeInfo.text}</Text>}

                        {/* MoM comparison (only checks if prev exists) */}
                        {(() => {
                            const change = (latestScore != null && prevScore != null) ? pctChange(latestScore, prevScore) : null;
                            const changeAbs = change != null && isFinite(change) ? Math.abs(change) : null;
                            if (prevScore == null) return <Text type="secondary">No previous month for comparison.</Text>;
                            if (changeAbs === null) return <Text type="secondary">Comparison unavailable.</Text>;
                            const trendColor = isFinite(change) ? (change > 0 ? "#3f8600" : "#cf1322") : "#666";
                            return (
                                <div style={{ display: "flex", alignItems: "center", gap: 8, color: trendColor, fontWeight: 600 }}>
                                    {isFinite(change) && (change > 0 ? (
                                        <ArrowUpOutlined style={{ color: "inherit" }} />
                                    ) : (
                                        <ArrowDownOutlined style={{ color: "inherit" }} />
                                    ))}
                                    <span style={{ color: "inherit" }}>
                                        {isFinite(change)
                                            ? `${changeAbs.toFixed(2)}% ${change > 0 ? "improvement" : "down"}`
                                            : "Large change"}{" "}
                                        from {formatMonthLabel(prevMonth)}
                                    </span>
                                </div>
                            );
                        })()}

                        {/* Breakdown trigger */}
                        <Button
                            type="link"
                            icon={<PieChartOutlined />}
                            onClick={openBreakdown}
                            style={{ padding: 0, width: "fit-content" }}
                        >
                            Click here to see breakdown
                        </Button>
                    </div>
                )}
            </Card>

            {/* Trend Modal */}
            <Modal
                title="Security Score Trend (latest 12 months)"
                open={trendOpen}
                onCancel={() => setTrendOpen(false)}
                footer={null}
                width={720}
            >
                {state.loading ? (
                    <Skeleton active paragraph={{ rows: 4 }} />
                ) : !last12?.length ? (
                    <NoDataEmpty title="No score history yet" desc="Once you upload monthly metrics, your 12-month trend will appear here." />
                ) : (
                    <div style={{ width: "100%", height: 360 }}>
                        <ResponsiveContainer width="100%" height="100%">
                            <LineChart data={last12} margin={{ top: 10, right: 16, left: 0, bottom: 10 }}>
                                <CartesianGrid strokeDasharray="3 3" />
                                <XAxis dataKey="label" />
                                <YAxis domain={[0, 100]} />
                                <ReTooltip formatter={(v) => Number(v).toFixed(2)} labelFormatter={(l) => l} />
                                <Line type="monotone" dataKey="score" dot />
                            </LineChart>
                        </ResponsiveContainer>
                    </div>
                )}
            </Modal>

            {/* Breakdown Modal */}
            <Modal
                title="Security Score Breakdown"
                open={breakdownOpen}
                onCancel={() => setBreakdownOpen(false)}
                footer={null}
                width={520}
            >
                {breakdownLoading ? (
                    <Skeleton active paragraph={{ rows: 6 }} />
                ) : breakdownError ? (
                    <Alert type="warning" showIcon message="Breakdown unavailable." description={breakdownError} />
                ) : !breakdown?.components ? (
                    <NoDataEmpty title="No breakdown available" desc="We’ll show component contributions after metrics are ingested." />
                ) : (
                    <>
                        <Text type="secondary" style={{ fontSize: 12 }}>
                            Based on metrics for <b>{formatMonthLabel(breakdown.latest_month)}</b>
                        </Text>
                        <Divider style={{ margin: "12px 0" }} />
                        <ComponentRow label="Prevent" value={breakdown.components.prevent} />
                        <ComponentRow label="Prepare" value={breakdown.components.prepare} />
                        <ComponentRow label="Continue" value={breakdown.components["continue"]} />
                        <ComponentRow label="Constrain" value={breakdown.components.constrain} />
                        <ComponentRow label="Recover" value={breakdown.components.recover} />
                        <ComponentRow label="Understand" value={breakdown.components.understand} />
                    </>
                )}
            </Modal>

            {/* Formulas / Info Modal */}
            <Modal
                title="How the score is calculated"
                open={formulasOpen}
                onCancel={() => setFormulasOpen(false)}
                footer={null}
                width={1100}
            >
                <Typography.Paragraph style={{ marginBottom: 8 }}>
                    Each component is normalised to <b>0–1</b>. For higher is better metrics, it is direct (<Typography.Text code>value / 100</Typography.Text>);
                    for lower is better metrics, it is inverse (<Typography.Text code>1 − value / max(value)</Typography.Text>).
                </Typography.Paragraph>

                <Divider />

                {[
                    ["Prevent", "0.5·patch_compliance_pct + 0.5·(1 − mean_time_to_patch_days/max)"],
                    ["Prepare", "training_completion_rate_pct"],
                    ["Continue", "0.5·system_availability_pct + 0.5·(1 − mean_time_to_contain_hours/max)"],
                    ["Constrain", "0.5·(1 − mean_time_to_detect_mins/max) + 0.5·(1 − security_incidents_count/max)"],
                    ["Recover", "(1 − mean_time_to_resolve_days/max)"],
                    ["Understand", "1 − phishing_simulation_click_rate_pct"],
                ].map(([label, formula]) => (
                    <div
                        key={label}
                        style={{
                            display: "grid",
                            gridTemplateColumns: "140px 1fr",
                            gap: 12,
                            alignItems: "baseline",
                            marginBottom: 10,
                        }}
                    >
                        <Typography.Text strong>{label}</Typography.Text>
                        <div
                            style={{
                                background: "rgba(0,0,0,0.03)",
                                border: "1px solid #f0f0f0",
                                borderRadius: 8,
                                padding: "6px 10px",
                                fontFamily: "ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, 'Liberation Mono', 'Courier New', monospace",
                                fontSize: 13,
                                whiteSpace: "nowrap",
                                overflowX: "auto",
                            }}
                        >
                            {formula}
                        </div>
                    </div>
                ))}

                <Typography.Paragraph type="secondary" style={{ marginTop: 6 }}>
                    <b>Note:</b> <Typography.Text code>max</Typography.Text> is computed across your own historical data for that metric (dataset-relative normalisation).
                </Typography.Paragraph>

                <Divider />

                <div
                    style={{
                        background: "rgba(24, 144, 255, 0.06)",
                        border: "1px dashed #91caff",
                        borderRadius: 8,
                        padding: "10px 12px",
                        marginBottom: 12,
                    }}
                >
                    <Typography.Text strong>Overall</Typography.Text>{" "}
                    <Typography.Text type="secondary">(0–100)</Typography.Text>
                    <div
                        style={{
                            marginTop: 6,
                            fontFamily: "ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, 'Liberation Mono', 'Courier New', monospace",
                            fontSize: 13,
                            whiteSpace: "nowrap",
                            overflowX: "auto",
                        }}
                    >
                        {`[W(prevent)·Prevent + W(prepare)·Prepare + W(continue)·Continue + W(constrain)·Constrain + W(recover)·Recover + W(understand)·Understand] * 100`}
                    </div>
                    <div style={{ marginTop: 6 }}>
                        <Text type="secondary" style={{ fontSize: 12 }}>
                            Current weights:&nbsp;
                            <Text code>
                                W(prevent)={currentWeights.prevent ?? 0.2}, W(prepare)={currentWeights.prepare ?? 0.1}, W(continue)={currentWeights.continue ?? 0.2},{" "}
                                W(constrain)={currentWeights.constrain ?? 0.2}, W(recover)={currentWeights.recover ?? 0.2}, W(understand)={currentWeights.understand ?? 0.1}
                            </Text>
                        </Text>
                    </div>
                </div>

                <Button type="primary" onClick={openWeights}>
                    Adjust weights here
                </Button>
            </Modal>

            {/* Adjust Weights Modal */}
            <Modal
                title="Adjust score weights (must sum to 1)"
                open={weightsOpen}
                onCancel={() => { setWeightsOpen(false); setFormulasOpen(true); }}
                okText="Save"
                onOk={onSaveWeights}
                confirmLoading={weightsSaving}
                okButtonProps={{ disabled: !draftValid }}
            >
                {weightsError && (
                    <Alert type="error" showIcon message="Failed to save weights" description={weightsError} style={{ marginBottom: 12 }} />
                )}

                <Form layout="vertical">
                    <Form.Item label="Prevent">
                        <InputNumber min={0} max={1} step={0.01} value={draftWeights.prevent}
                            onChange={(v) => setDraftWeights((w) => ({ ...w, prevent: Number(v ?? 0) }))} />
                    </Form.Item>
                    <Form.Item label="Prepare">
                        <InputNumber min={0} max={1} step={0.01} value={draftWeights.prepare}
                            onChange={(v) => setDraftWeights((w) => ({ ...w, prepare: Number(v ?? 0) }))} />
                    </Form.Item>
                    <Form.Item label="Continue">
                        <InputNumber min={0} max={1} step={0.01} value={draftWeights.continue}
                            onChange={(v) => setDraftWeights((w) => ({ ...w, continue: Number(v ?? 0) }))} />
                    </Form.Item>
                    <Form.Item label="Constrain">
                        <InputNumber min={0} max={1} step={0.01} value={draftWeights.constrain}
                            onChange={(v) => setDraftWeights((w) => ({ ...w, constrain: Number(v ?? 0) }))} />
                    </Form.Item>
                    <Form.Item label="Recover">
                        <InputNumber min={0} max={1} step={0.01} value={draftWeights.recover}
                            onChange={(v) => setDraftWeights((w) => ({ ...w, recover: Number(v ?? 0) }))} />
                    </Form.Item>
                    <Form.Item label="Understand">
                        <InputNumber min={0} max={1} step={0.01} value={draftWeights.understand}
                            onChange={(v) => setDraftWeights((w) => ({ ...w, understand: Number(v ?? 0) }))} />
                    </Form.Item>
                </Form>

                <Space direction="vertical" style={{ width: "100%" }}>
                    <div>
                        Total:&nbsp;
                        <Text code>{totalDraft.toFixed(2)}</Text>{" "}
                        {!draftValid && <Text type="danger">(must equal 1.00)</Text>}
                    </div>
                    <Space>
                        <Button
                            onClick={() =>
                                setDraftWeights({
                                    prevent: 0.2, prepare: 0.1, continue: 0.2, constrain: 0.2, recover: 0.2, understand: 0.1,
                                })
                            }
                        >
                            Reset to defaults
                        </Button>
                        <Button
                            onClick={() => {
                                const total = Object.values(draftWeights).reduce((a, b) => a + b, 0) || 1;
                                setDraftWeights(Object.fromEntries(Object.entries(draftWeights).map(([k, v]) => [k, Number(v) / total])));
                            }}
                        >
                            Normalise to 1
                        </Button>
                    </Space>

                    {weightsUpdatedDate && (
                        <Text type="secondary" style={{ fontSize: 12 }}>
                            Last updated:&nbsp;<b>{SG_FMT.format(weightsUpdatedDate)}</b>
                        </Text>
                    )}
                </Space>
            </Modal>
        </>
    );
}
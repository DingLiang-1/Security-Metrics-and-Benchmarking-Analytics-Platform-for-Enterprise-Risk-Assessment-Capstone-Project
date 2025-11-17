"use client";

import { Row, Col } from "antd";
import MetricGraph from "@/features/metric-calculator/components/MetricGraph";
import PeerComparisonTable from "@/features/metric-calculator/components/PeerComparisonTable";
import useSummary from "@/features/vulnerability-asset-summary/hooks/useSummary";
import VulnerabilitySummaryCard from "@/features/vulnerability-asset-summary/components/VulnerabilitySummaryCard";
import TopAssetsAtRiskCard from "@/features/vulnerability-asset-summary/components/TopAssetsAtRiskCard";
import SecurityScoreCard from "@/features/security-score/components/SecurityScoreCard";
import { useAuth } from "@/features/auth/hooks/AuthProvider";
import { useEffect } from 'react';
import { useGlobalAlert } from "@/shared/global-alert/hooks/GlobalAlertProvider";
import { useGlobalLoading } from "@/shared/global-loading/hooks/GlobalLoadingProvider";
import "./dashboard.css";

export default function DashboardPage() {
    const { isAuthenticated } = useAuth();

    // Wait until auth state is known to avoid flicker and wasted calls
    if (isAuthenticated === "loading") return null;
    if (isAuthenticated !== "auth") return null; // AuthProvider will redirect to /login


    const { openGlobalAlert } = useGlobalAlert();
    const { openGlobalLoadingSpinner, closeGlobalLoadingSpinner } = useGlobalLoading();

    // backend infers user from JWT, so no userId param needed
    const { summary, assets, loading, setFetchNewCalculation} = useSummary({ limit: 5 });

    return (
        <div style={{ padding: 8 }}>
            <Row className="rowTop" gutter={[16, 16]}>
                <Col xs={24} lg={8}>
                    <SecurityScoreCard />
                </Col>

                <Col xs={24} lg={16}>
                    <MetricGraph />
                </Col>
            </Row>

            <Row className="rowBottom" gutter={[16, 16]} style={{ marginTop: 8 }}>
                <Col xs={24} xl={8}>
                    <PeerComparisonTable />
                </Col>

                <Col xs={24} xl={8}>
                    <VulnerabilitySummaryCard data={summary} loading={loading} setFetchNewCalculation = {setFetchNewCalculation}/>
                </Col>

                <Col xs={24} xl={8}>
                    <TopAssetsAtRiskCard data={assets} loading={loading} setFetchNewCalculation = {setFetchNewCalculation} />
                </Col>
            </Row>
        </div>
    );
}






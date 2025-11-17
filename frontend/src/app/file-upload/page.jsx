'use client';
import React, { useState, useEffect } from 'react';
import { Typography, Button } from 'antd';
import { DownloadOutlined } from '@ant-design/icons';
import UploadCategorySelector from '@/features/file-upload/components/UploadCategorySelector';
import SingleFileUpload from '@/features/file-upload/components/SingleFileUpload';
import NetworkFilesUpload from '@/features/file-upload/components/NetworkFilesUpload';
import { theme } from "@/theme/themeConfig";
import { http } from "@/app/lib/http";

const { Title, Text } = Typography;

export default function UploadPage() {
    const [fileCategory, setFileCategory] = useState('metrics');
    const [networkStep, setNetworkStep] = useState(0);

    // template links 
    const templateLinks = {
        metrics: '/templates/metrics_template.csv',
        vulnerabilities: '/templates/vulnerabilities_template.csv',
        network: [
            '/templates/network_step1_asset_template.csv',
            '/templates/network_step2_assetfuncdependen_template.csv',
            '/templates/network_step3_components_template.csv',
            '/templates/network_step4_componentfuncdependen_template.csv',
            '/templates/network_step5__vulnerabilities_template.csv',
        ],
    };

    // fetch current step from backend when category is "network", for file download 
    const refreshNetworkProgress = async () => {
        try {
            const { data } = await http.get("/file-upload/network-progress");
            console.log("Backend response:", data);
            if (data.active && data.completed >= 0) {
                setNetworkStep(data.completed);
            } else {
                setNetworkStep(0);
            }
        } catch (err) {
            console.error("Failed to fetch network progress:", err);
            setNetworkStep(0);
        }
    };

    // fetch network step once when page first loads or category switches to 'network'
    useEffect(() => {
        if (fileCategory === "network") {
            refreshNetworkProgress();
        }
    }, [fileCategory]);

    // reset batch on mount
    useEffect(() => {
        const resetNetworkProgress = async () => {
            try {
                await http.post("/file-upload/network-reset");
                console.log("Network batch reset successfully");
                setNetworkStep(0);
            } catch (err) {
                console.error("Failed to reset network batch:", err);
            }
        };
        resetNetworkProgress();
    }, []); // run on mount

    // for debugging, console.log the uploaded files
    useEffect(() => {
        const fetchUploadedFiles = async () => {
            try {
                const { data } = await http.get("/file-upload/network-files");
                console.log("Uploaded files:", data.files);
            } catch (err) {
                console.error("Failed to fetch uploaded files:", err);
            }
        };
        fetchUploadedFiles();
    }, []);

    // get download link
    const getDownloadLink = () => {
        if (fileCategory === 'network') {
            return templateLinks.network[networkStep] || null;
        }
        return templateLinks[fileCategory] || null;
    };

    const downloadLink = getDownloadLink();

    return (
        <div
            style={{
                minHeight: '100vh',
                backgroundColor: theme.token.colorBgContainer,
                padding: '24px 0',
            }}
        >
            <div
                style={{
                    maxWidth: '2000px',
                    margin: '0 auto',
                    padding: '0 32px',
                }}
            >
                {/* Page Title */}
                <Title level={1} style={{ marginBottom: 8 }}>
                    File Upload
                </Title>

                {/* Subtitle */}
                <Text type="secondary" style={{ fontSize: 16 }}>
                    Drag & drop or browse to upload your <b>.csv</b> / <b>.xlsx</b> file (max 10 MB).{" "}
                    Each file will be validated before being stored.
                </Text>

                {/* Upload Category Selector inside Card + Template Link */}
                <div
                    style={{
                        marginTop: 28,
                        marginBottom: 20,
                        display: 'flex',
                        alignItems: 'flex-end',
                        gap: 16,
                    }}
                >
                    <UploadCategorySelector
                        value={fileCategory}
                        onChange={(value) => {
                            setFileCategory(value);
                            setNetworkStep(0);
                        }}
                    />

                    {/* Download link */}
                    {downloadLink && (
                        <Button
                            type="link"
                            icon={<DownloadOutlined />}
                            href={downloadLink}
                            target="_blank"
                            style={{ paddingLeft: 0 }}
                        >
                            Download Template
                        </Button>
                    )}
                </div>

                {/* Conditional Rendering for Each Upload Flow */}
                {fileCategory === 'metrics' && <SingleFileUpload key="metrics" category="metrics" />}
                {fileCategory === 'vulnerabilities' && <SingleFileUpload key="vulnerabilities" category="vulnerabilities" />}

                {fileCategory === 'network' && (<NetworkFilesUpload onUploadComplete={refreshNetworkProgress} />)}
            </div>
        </div>
    );
}

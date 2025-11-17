"use client";
import React from "react";
import { Card, Form, Input, Button, Typography, Result, ConfigProvider } from "antd";
import { requestPasswordReset } from "@/features/auth/api/auth.api";

const BRAND_BLUE = "#001529";

export default function ForgotPasswordPage() {
    const [loading, setLoading] = React.useState(false);
    const [sent, setSent] = React.useState(false);
    const [submittedEmail, setSubmittedEmail] = React.useState("");

    const onFinish = async (values) => {
        setLoading(true);
        setSubmittedEmail(values.email);
        try {
            await requestPasswordReset(values.email);
        } catch {
            // intentionally ignore to avoid email enumeration
        } finally {
            setLoading(false);
            setSent(true); // show the "sent" message regardless
        }
    };


    return (
        <ConfigProvider
            theme={{
                token: {
                    colorPrimary: BRAND_BLUE,
                    colorPrimaryHover: "#02223b",
                    colorPrimaryActive: "#021a2f",
                    borderRadius: 12,
                },
            }}
        >
            <div style={{ display: "grid", placeItems: "center", minHeight: "100vh", padding: 24 }}>
                <Card title="Forgot password" style={{ width: "100%", maxWidth: 420 }}>
                    {sent ? (
                        <Result
                            status="success"
                            title="Reset link sent"
                            subTitle={
                                <>
                                    If an account exists for <strong>{submittedEmail}</strong>, we’ve emailed a
                                    password reset link. Please check your inbox (and spam).
                                </>
                            }
                            extra={
                                <Button onClick={() => setSent(false)} type="primary">
                                    Send another email
                                </Button>
                            }
                        />
                    ) : (
                        <>
                            <Typography.Paragraph>
                                Please enter your account email. We’ll send a reset link if it exists.
                            </Typography.Paragraph>
                            <Form layout="vertical" onFinish={onFinish}>
                                <Form.Item
                                    name="email"
                                    label="Email"
                                    rules={[{ required: true, type: "email", message: "Enter a valid email" }]}
                                >
                                    <Input placeholder="you@example.com" />
                                </Form.Item>
                                <Button type="primary" htmlType="submit" loading={loading} block color="#001529">
                                    Send reset link
                                </Button>
                            </Form>
                        </>
                    )}
                </Card>
            </div>
        </ConfigProvider>
    );

}

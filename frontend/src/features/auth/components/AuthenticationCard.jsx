"use client";

import React, { useState } from "react";
import { Card, Form, Input, Button, Alert, Typography } from "antd";
import { useAuth } from "@/features/auth/hooks/AuthProvider";

export default function AuthenticationCard() {
  const { login } = useAuth();
  const [form] = Form.useForm();
  const [submitting, setSubmitting] = useState(false);
  const [status, setStatus] = useState(null); // "success" | "error" | null
  const [statusMsg, setStatusMsg] = useState("");

  const onFinish = async (values) => {
    setSubmitting(true);
    setStatus(null);
    try {
      await login(values.userId.trim(), values.password);
      setStatus("success");
      setStatusMsg("Login successful.");
    } catch (e) {
      setStatus("error");
      setStatusMsg(e?.response?.data?.detail || e?.message || "Login failed.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div style={{ display: "grid", placeItems: "center", minHeight: "60vh", padding: 24 }}>
      <Card
        title={
          <div>
            <Typography.Text
              strong
              style={{ fontSize: 30, display: "block" }}
            >
              Hello there!
            </Typography.Text>
            <div style={{ fontSize: 13, color: "#666", marginBottom: 6 }}>
              Please enter your credentials to access your account.
            </div>
          </div>
        }
        styles={{
          header: {
            paddingTop: 20,  
            paddingBottom: 16
          },
        }}
        style={{ width: "100%", maxWidth: 420 }}
      >
        <Form layout="vertical" form={form} onFinish={onFinish}>
          <Form.Item
            name="userId"
            label="User ID"
            rules={[{ required: true, message: "Please enter your User ID" }]}
          >
            <Input placeholder="User ID" autoComplete="username" />
          </Form.Item>

          <Form.Item
            name="password"
            label="Password"
            rules={[{ required: true, message: "Please enter your password" }]}
          >
            <Input.Password placeholder="••••••••" autoComplete="current-password" />
          </Form.Item>

          <Button
            htmlType="submit"
            block
            loading={submitting}
            style={{
              backgroundColor: "#001529",
              color: "#fff",
              borderColor: "#001529",
              borderRadius: 9999,
              height: 44,
              fontWeight: 600,
              marginTop: 10
            }}
          >
            Sign in
          </Button>

          {status && (
            <div style={{ marginTop: 12 }}>
              <Alert
                message={status === "success" ? "Success" : "Error"}
                description={statusMsg}
                type={status}
                showIcon
              />
            </div>
          )}
        </Form>
      </Card>
    </div>
  );
}

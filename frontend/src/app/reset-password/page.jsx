"use client";
import React from "react";
import { useSearchParams, useRouter } from "next/navigation";
import { Card, Form, Input, Button, message, Typography } from "antd";
import { resetPasswordWithToken } from "@/features/auth/api/auth.api";

const COMMON_PASSWORDS = new Set([
  "password",
  "123456",
  "123456789",
  "qwerty",
  "111111",
  "abc123",
  "password1",
]);

export default function ResetPasswordFromTokenPage() {
  const sp = useSearchParams();
  const router = useRouter();
  const token = sp.get("token") || "";
  const [loading, setLoading] = React.useState(false);
  const [form] = Form.useForm();

  const validatePasswordStrength = (_, value) => {
    if (!value) return Promise.resolve(); 

    const errors = [];

    if (value.length < 12) {
      errors.push("Password must be at least 12 characters long.");
    }
    if (!/[A-Z]/.test(value)) {
      errors.push("Password must contain at least one uppercase letter.");
    }
    if (!/[a-z]/.test(value)) {
      errors.push("Password must contain at least one lowercase letter.");
    }
    if (!/[0-9]/.test(value)) {
      errors.push("Password must contain at least one digit.");
    }
    if (!/[^\w\s]/.test(value)) {
      errors.push("Password must contain at least one symbol (e.g. !@#$%).");
    }
    if (/\s/.test(value)) {
      errors.push("Password must not contain spaces.");
    }
    if (COMMON_PASSWORDS.has(value.toLowerCase())) {
      errors.push("Password is too common. Please choose something more unique.");
    }

    if (errors.length > 0) {
      return Promise.reject(new Error(errors[0]));
    }
    return Promise.resolve();
  };

  const onFinish = async (values) => {
    if (values.newPassword !== values.confirmPassword) {
      message.error("Passwords do not match");
      return;
    }

    setLoading(true);
    try {
      await resetPasswordWithToken(token, values.newPassword);
      message.success("Password reset successful — please log in.");
      router.push("/login");
    } catch (e) {
      const apiDetail = e?.response?.data?.detail;
      let errorMessage = "Invalid or expired link";

      if (
        apiDetail &&
        typeof apiDetail === "object" &&
        Array.isArray(apiDetail.errors)
      ) {
        errorMessage = apiDetail.errors.join(" ");
      } else if (typeof apiDetail === "string") {
        errorMessage = apiDetail;
      } else if (e?.message && typeof e.message === "string") {
        errorMessage = e.message;
      }

      message.error(errorMessage); 
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ display: "grid", placeItems: "center", minHeight: "60vh", padding: 24 }}>
      <Card title="Set a new password" style={{ width: "100%", maxWidth: 420 }}>
        <Typography.Paragraph>Enter your new password below.</Typography.Paragraph>
        <Form layout="vertical" form={form} onFinish={onFinish}>
          <Form.Item
            name="newPassword"
            label="New Password"
            rules={[
              { required: true, message: "Please enter a new password" },
              { validator: validatePasswordStrength },
            ]}
            hasFeedback
          >
            <Input.Password placeholder="••••••••" autoComplete="new-password" />
          </Form.Item>

          <Form.Item
            name="confirmPassword"
            label="Confirm New Password"
            dependencies={["newPassword"]}
            hasFeedback
            rules={[
              { required: true, message: "Please confirm your new password" },
              ({ getFieldValue }) => ({
                validator(_, value) {
                  const pw = getFieldValue("newPassword");
                  if (!value || pw === value) {
                    return Promise.resolve();
                  }
                  return Promise.reject(new Error("The two passwords do not match."));
                },
              }),
            ]}
          >
            <Input.Password placeholder="••••••••" autoComplete="new-password" />
          </Form.Item>

          <Button type="primary" htmlType="submit" loading={loading} block>
            Reset password
          </Button>
        </Form>
      </Card>
    </div>
  );
}

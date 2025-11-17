"use client";

import React, { useState } from "react";
import { Card, Form, Input, Button, message } from "antd";
import { useAuth } from "@/features/auth/hooks/AuthProvider";

const COMMON_PASSWORDS = new Set([
  "password",
  "123456",
  "123456789",
  "qwerty",
  "111111",
  "abc123",
  "password1",
]);

export default function ResetPasswordCard() {
  const { resetUserPassword, user } = useAuth();
  const [form] = Form.useForm();
  const [submitting, setSubmitting] = useState(false);

  // Map to backend `user_identifiers` parameter
  const userIdentifiers = [user && user.userId].filter(Boolean);

  const validatePasswordStrength = (_, value) => {
    // Let "required" rule handle empty values
    if (!value) return Promise.resolve();

    const errors = [];

    // Length >= 12
    if (value.length < 12) {
      errors.push("Password must be at least 12 characters long.");
    }

    // Character types
    if (!/[A-Z]/.test(value)) {
      errors.push("Password must contain at least one uppercase letter.");
    }
    if (!/[a-z]/.test(value)) {
      errors.push("Password must contain at least one lowercase letter.");
    }
    if (!/[0-9]/.test(value)) {
      errors.push("Password must contain at least one digit.");
    }
    // Symbol: [^\w\s]
    if (!/[^\w\s]/.test(value)) {
      errors.push("Password must contain at least one symbol (e.g. !@#$%).");
    }

    // No spaces
    if (/\s/.test(value)) {
      errors.push("Password must not contain spaces.");
    }

    // Very common passwords
    if (COMMON_PASSWORDS.has(value.toLowerCase())) {
      errors.push("Password is too common. Please choose something more unique.");
    }

    // Must not contain user identifiers (here: userId)
    if (userIdentifiers.length > 0) {
      const loweredPw = value.toLowerCase();
      for (const ident of userIdentifiers) {
        const identStr = String(ident || "").toLowerCase();
        if (identStr && loweredPw.includes(identStr)) {
          errors.push("Password must not contain your username or email.");
          break;
        }
      }
    }

    if (errors.length > 0) {
      // AntD shows one message per rule, so show the first
      return Promise.reject(new Error(errors[0]));
    }

    return Promise.resolve();
  };

  const onFinish = async (values) => {
    try {
      setSubmitting(true);
      await resetUserPassword(values.password);
      message.success("Password updated");
      form.resetFields();
    } catch (e) {
      // 1) Handle invalid / expired token clearly
      if (e?.response?.status === 401) {
        message.error("Session expired. Please log in again.");
        return;
      }

      // 2) Safely read backend detail
      const apiDetail = e?.response?.data?.detail;
      let errorMessage = "Failed to update password. Please try again.";

      // Backend shape: { detail: { code: "weak_password", errors: [...] } }
      if (
        apiDetail &&
        typeof apiDetail === "object" &&
        Array.isArray(apiDetail.errors)
      ) {
        errorMessage = apiDetail.errors.join(" ");
      } else if (typeof apiDetail === "string") {
        errorMessage = `Failed to update password: ${apiDetail}`;
      } else if (e?.message && typeof e.message === "string") {
        errorMessage = `Failed to update password: ${e.message}`;
      }

      message.error(errorMessage);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div style={{ display: "grid", placeItems: "center", minHeight: "60vh", padding: 24 }}>
      <Card title="Reset Password" style={{ width: "100%", maxWidth: 420 }}>
        <Form layout="vertical" form={form} onFinish={onFinish}>
          <Form.Item
            name="password"
            label="New Password"
            rules={[
              { required: true, message: "Please enter a new password" },
              { validator: validatePasswordStrength },
            ]}
            hasFeedback
          >
            <Input.Password placeholder="New password" autoComplete="new-password" />
          </Form.Item>

          <Form.Item
            name="confirmPassword"
            label="Confirm New Password"
            dependencies={["password"]}
            hasFeedback
            rules={[
              { required: true, message: "Please confirm your new password" },
              ({ getFieldValue }) => ({
                validator(_, value) {
                  const pw = getFieldValue("password");
                  if (!value || pw === value) {
                    return Promise.resolve();
                  }
                  return Promise.reject(new Error("The two passwords do not match."));
                },
              }),
            ]}
          >
            <Input.Password placeholder="Confirm new password" autoComplete="new-password" />
          </Form.Item>

          <Button type="primary" htmlType="submit" block loading={submitting}>
            Update password
          </Button>
        </Form>
      </Card>
    </div>
  );
}

// Handles upload result summaries (success, errors, warnings, conflicts)
// Displays validation issues and confirmation modals for file overwrites

import React, { useState } from "react";
import { Card, Typography, List, Button, ConfigProvider, Tooltip } from "antd";
import {
  ExclamationCircleOutlined,
  CheckCircleOutlined,
  UploadOutlined,
} from "@ant-design/icons";
import { theme } from "@/theme/themeConfig";
import MetricsConflictModal from "./MetricsConflictModal";

const { Text } = Typography;

export default function UploadSummaryCard({
  status, // "success" / "error" / "warnings" / "conflict" // for network: "summary"/"pending"/
  issues = {}, // object: { errors: [], warnings: [] }
  fileInfo, // info about the uploaded file(s)
  onOverwrite, // callback when user confirms to overwrite data
  onConfirm, // callback when user confirms upload despite warnings
  onReplace, // callback when user clicks "Replace File"
}) {
  // Modal state for conflict review
  const [open, setOpen] = useState(false);

  // This component will not show at all if no file has been uploaded
  if (!status) return null;

  // --- Helpers ------------------------------------------------------

  // Render bullet list
  const renderList = (arr = []) =>
    arr.length > 0 ? (
      <List
        size="small"
        dataSource={arr}
        renderItem={(msg) => (
          <List.Item style={{ color: theme.token.colorDefault }}>
            • {msg}
          </List.Item>
        )}
        style={{ marginTop: 6, paddingLeft: 24 }}
      />
    ) : null;

  // Render issues (errors + warnings)
  const renderIssues = (issuesObj) => (
    <>
      {/* Errors */}
      {issuesObj?.errors?.length > 0 && (
        <div style={{ marginTop: 24 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
            <ExclamationCircleOutlined
              style={{ color: theme.token.colorError, fontSize: 18 }}
            />
            <Text strong type="danger">
              {issuesObj.errors.length} Error
              {issuesObj.errors.length > 1 ? "s" : ""}
            </Text>
          </div>
          <Text
            type="secondary"
            style={{ display: "block", marginTop: 4, marginLeft: 26 }}
          >
            Please replace the file as it contains validation errors.
          </Text>
          <div>{renderList(issuesObj.errors)}</div>

          {/* Warnings below errors */}
          {issuesObj?.warnings?.length > 0 && (
            <div style={{ marginTop: 20 }}>
              <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                <ExclamationCircleOutlined
                  style={{ color: theme.token.colorWarning, fontSize: 18 }}
                />
                <Text strong style={{ color: theme.token.colorWarning }}>
                  {issuesObj.warnings.length} Warning
                  {issuesObj.warnings.length > 1 ? "s" : ""}
                </Text>
              </div>
              <Text
                type="secondary"
                style={{ display: "block", marginTop: 4, marginLeft: 26 }}
              >
                These warnings do not block the upload. However, please review
                them to ensure data validity.
              </Text>
              <div>{renderList(issuesObj.warnings)}</div>
            </div>
          )}
        </div>
      )}

      {/* Warnings Section Only, when there are no errors detected */}
      {issues?.errors?.length === 0 && issues?.warnings?.length > 0 && (
        <div style={{ marginTop: 24 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
            <ExclamationCircleOutlined
              style={{ color: theme.token.colorWarning, fontSize: 18 }}
            />
            <Text strong style={{ color: theme.token.colorWarning }}>
              {issuesObj.warnings.length} Warning
              {issuesObj.warnings.length > 1 ? "s" : ""}
            </Text>
          </div>
          <Text
            type="secondary"
            style={{ display: "block", marginTop: 4, marginLeft: 26 }}
          >
            These warnings do not block the upload. However, please review them
            to ensure data validity. Confirm upload only if acceptable.
          </Text>
          {renderList(issuesObj.warnings)}
        </div>
      )}
    </>
  );

  // Used only when handling multi-file uploads (infrastructure network files)
  // Displays a table summarising all uploaded files
  // After the table, calls renderIssues() to display validation messages beneath it
  const renderNetworkSummary = (files = []) => (
    <Card
      variant="outlined"
      style={{
        borderRadius: 10,
        backgroundColor: theme.token.colorBgContainer,
        marginTop: 20,
        paddingBottom: 20,
      }}
    >
      <Text strong style={{ fontSize: 18, display: "block", marginBottom: 12 }}>
        Uploaded Network Files Summary
      </Text>

      {/* Header */}
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "2fr 2fr",
          padding: "12px 16px",
          backgroundColor: theme.token.colorBgLayout,
          borderRadius: 8,
          border: `1px solid ${theme.token.colorBorder}`,
        }}
      >
        <Text strong>File Name</Text>
        <Text strong>File Type</Text>
      </div>

      {/* Rows */}
      {files.map((f, i) => (
        <div
          key={i}
          style={{
            display: "grid",
            gridTemplateColumns: "2fr 2fr",
            padding: "10px 16px",
            borderBottom: "1px solid #f0f0f0",
          }}
        >
          <Text>{f.filename}</Text>
          <Text>{f.type}</Text>
        </div>
      ))}

      {renderIssues(issues)}

      {/* Confirm Upload Button (hidden after success) */}
      {status !== "done" && (
        <div style={{ textAlign: "center", marginTop: 24 }}>
          <Button
            type="primary"
            icon={<UploadOutlined />}
            style={{
              width: 200,
              height: 40,
              fontSize: 15,
              fontWeight: 500,
            }}
            onClick={onConfirm}
          >
            Confirm Upload
          </Button>
        </div>
      )}

      {/* Success Message */}
      {status === "done" && (
        <>
          <div
            style={{
              marginTop: 24,
              backgroundColor: theme.token.colorBgSuccess,
              border: `1px solid ${theme.token.colorBorderSuccess}`,
              color: theme.token.colorTextSuccess,
              padding: "16px 20px",
              borderRadius: 8,
              fontWeight: 500,
              display: "flex",
              alignItems: "center",
              gap: 8,
            }}
          >
            <CheckCircleOutlined />
            <span>
              {fileInfo?.message ||
                "All 5 files have been successfully validated and uploaded."}
            </span>
          </div>

          {/* Back to Dashboard Button */}
          <div style={{ textAlign: "center", marginTop: 20 }}>
            <Button
              type="primary"
              style={{
                width: 200,
                height: 40,
                fontSize: 15,
                fontWeight: 500,
                backgroundColor: theme.token.colorPrimary,
                borderColor: theme.token.colorPrimary,
              }}
              onClick={() => (window.location.href = "/dashboard")}
            >
              Back to Dashboard
            </Button>
          </div>
        </>
      )}
    </Card>
  );

  // --- Branches -----------------------------------------------------

  // Network flow
  // If all the uploaded data is okay for network, show summary before committing to the upload
  if (
    (status === "summary" || status === "done" || status === "commiterror") &&
    fileInfo?.category === "network"
  ) {
    return renderNetworkSummary(fileInfo.files);
  }

  // Conflict (metrics overwrite)
  if (status === "conflict") {
    const months = issues?.months || [];
    const existingValues = issues?.existingValues || {};
    const newValues = issues?.newValues || {}; // optional: backend-provided new metrics

    // Build table rows/cols
    const rows = Object.entries(existingValues).map(([month, metrics]) => ({
      key: month,
      month,
      ...(metrics || {}), // old values
      __new__: newValues[month] || {}, // store new values for cell comparison
    }));

    // Extract metric columns, excluding internal keys
    const metricKeys = rows.length
      ? Object.keys(rows[0]).filter(
          (k) => !["key", "month", "__new__"].includes(k)
        )
      : [];

    // Columns with side-by-side (old + new) display
    const columns = [
      {
        title: "Month",
        dataIndex: "month",
        key: "month",
        fixed: "left",
        width: 110,
      },
      ...metricKeys.map((metric) => ({
        title: metric,
        dataIndex: metric,
        key: metric,
        width: 140,
        align: "center",
        render: (oldVal, record) => {
          const newVal = record.__new__[metric];
          const changed =
            newVal !== undefined && newVal !== null && newVal !== oldVal;

          // Safely stringify any object values (prevents React crash)
          const displayOld =
            typeof oldVal === "object"
              ? JSON.stringify(oldVal)
              : oldVal ?? "-";
          const displayNew =
            typeof newVal === "object" ? JSON.stringify(newVal) : newVal;

          return (
            <div style={{ display: "flex", flexDirection: "column" }}>
              <span>{displayOld}</span>
              {changed && (
                <span
                  style={{
                    color: theme.token.colorTextSuccess,
                    fontWeight: 500,
                  }}
                >
                  ({displayNew})
                </span>
              )}
            </div>
          );
        },
      })),
    ];

    return (
      <ConfigProvider theme={theme}>
        <Card
          variant="outlined"
          style={{
            borderRadius: 10,
            backgroundColor: theme.token.colorBgContainer,
          }}
        >
          <div
            style={{
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
              marginBottom: 20,
            }}
          >
            <Text strong style={{ fontSize: 18 }}>
              Uploaded File Summary
            </Text>
          </div>

          <div
            style={{
              marginTop: 10,
              border: `1px solid ${theme.token.colorBorder}`,
              borderRadius: 8,
              overflow: "hidden",
            }}
          >
            <div
              style={{
                display: "grid",
                gridTemplateColumns: "2fr 2fr",
                padding: "12px 16px",
                backgroundColor: theme.token.colorBgLayout,
                borderBottom: `1px solid ${theme.token.colorBorder}`,
              }}
            >
              <Text strong>File Name</Text>
              <Text strong>File Type</Text>
            </div>

            <div
              style={{
                display: "grid",
                gridTemplateColumns: "2fr 2fr",
                padding: "10px 16px",
              }}
            >
              <Text>{fileInfo?.filename || "-"}</Text>
              <Text>{fileInfo?.category || "metrics"}</Text>
            </div>
          </div>

          <div
            style={{
              display: "flex",
              alignItems: "center",
              gap: 8,
              marginBottom: 8,
              marginTop: 24,
            }}
          >
            <ExclamationCircleOutlined
              style={{ color: theme.token.colorError, fontSize: 18 }}
            />
            <Text strong style={{ color: theme.token.colorError }}>
              Data overlap detected for certain months
            </Text>
          </div>

          <Text style={{ display: "block", marginTop: 4, marginLeft: 26 }}>
            Your upload includes months that already exist in the database.
            Review details before overwriting.
          </Text>

          <div style={{ marginTop: 8, marginLeft: 26 }}>
            <Text strong>Month(s):&nbsp;</Text>
            {months.length === 0 ? (
              <Text type="secondary">None</Text>
            ) : (
              <Text>{months.join(", ")}</Text>
            )}
          </div>

          <div style={{ display: "flex", gap: 12, justifyContent: "flex-end" }}>
            <Button onClick={onReplace}>Cancel & Replace File</Button>
            <Button type="primary" onClick={() => setOpen(true)}>
              Review & Overwrite
            </Button>
          </div>
        </Card>

        <MetricsConflictModal
          open={open}
          onClose={() => setOpen(false)}
          onOverwrite={onOverwrite}
          existingValues={issues.existingValues}
          newValues={issues.newValues}
        />
      </ConfigProvider>
    );
  }

  // Default single-file summary
  return (
    <ConfigProvider theme={theme}>
      <Card
        variant="outlined"
        style={{
          borderRadius: 10,
          backgroundColor: theme.token.colorBgLayout,
        }}
      >
        {/* Header */}
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            marginBottom: 20,
          }}
        >
          <Text strong style={{ fontSize: 18 }}>
            Uploaded File Summary
          </Text>
          {status !== "success" && (
            <Button type="default" onClick={onReplace}>
              Replace File
            </Button>
          )}
        </div>

        {/* File Info Table */}
        <div
          style={{
            marginTop: 10,
            border: `1px solid ${theme.token.colorBorder}`,
            borderRadius: 8,
            overflow: "hidden",
          }}
        >
          <div
            style={{
              display: "grid",
              gridTemplateColumns: "2fr 2fr",
              padding: "12px 16px",
              backgroundColor: theme.token.colorBgLayout,
              borderBottom: `1px solid ${theme.token.colorBorder}`,
            }}
          >
            <Text strong>File Name</Text>
            <Text strong>File Type</Text>
          </div>

          <div
            style={{
              display: "grid",
              gridTemplateColumns: "2fr 2fr",
              padding: "10px 16px",
            }}
          >
            <Text>{fileInfo?.filename || "-"}</Text>
            <Text>{fileInfo?.category || "metrics"}</Text>
          </div>
        </div>

        {/* Validation Messages */}
        {renderIssues(issues)}

        {/* Confirm Upload (for warnings) */}
        {status === "warnings" && (
          <div style={{ textAlign: "center", marginTop: 24 }}>
            <Button
              type="primary"
              onClick={onConfirm}
              style={{
                backgroundColor: theme.token.colorPrimary,
                borderColor: theme.token.colorPrimary,
                height: 40,
                width: 180,
                fontSize: 15,
              }}
            >
              Confirm Upload
            </Button>
          </div>
        )}

        {/* Success Message */}
        {status === "success" && (
          <>
            {/* Green success box */}
            <div
              style={{
                marginTop: 24,
                backgroundColor: theme.token.colorBgSuccess,
                border: `1px solid ${theme.token.colorBorderSuccess}`,
                color: theme.token.colorTextSuccess,
                padding: "16px 20px",
                borderRadius: 8,
                fontWeight: 500,
                display: "flex",
                alignItems: "center",
                gap: 8,
              }}
            >
              <CheckCircleOutlined />
              <span>
                {fileInfo?.message ||
                  "File successfully validated and uploaded."}
              </span>
            </div>

            {/* Button BELOW the green box */}
            {fileInfo?.category !== "network" && (
              <div style={{ textAlign: "center", marginTop: 16 }}>
                <Button
                  type="primary"
                  style={{
                    marginTop: 16,
                    backgroundColor: theme.token.colorPrimary,
                    borderColor: theme.token.colorPrimary,
                  }}
                  onClick={() => (window.location.href = "/dashboard")}
                >
                  Back to Dashboard
                </Button>
              </div>
            )}
          </>
        )}

        {/* Disabled Upload for Errors */}
        {status === "error" && (
          <div style={{ textAlign: "center", marginTop: 32 }}>
            <Tooltip
              title="File did not pass validation checks. Please replace the file."
              placement="top"
            >
              <Button
                type="primary"
                disabled
                icon={<UploadOutlined />}
                style={{
                  width: 180,
                  height: 40,
                  fontSize: 15,
                  cursor: "not-allowed",
                  opacity: 0.7,
                }}
              >
                Upload
              </Button>
            </Tooltip>
          </div>
        )}
      </Card>
    </ConfigProvider>
  );
}

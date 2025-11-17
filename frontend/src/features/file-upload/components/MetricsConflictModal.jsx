import React from "react";
import { Modal, Button, Alert, Table } from "antd";
import { theme } from "@/theme/themeConfig";

export default function MetricsConflictModal({
  open,
  onClose,
  onOverwrite,
  existingValues,
  newValues,
}) {
  const rows = Object.entries(existingValues).map(([month, metrics]) => ({
    key: month,
    month,
    ...(metrics || {}),
    __new__: newValues[month] || {},
  }));

  const metricKeys = rows.length
    ? Object.keys(rows[0]).filter(k => !["key", "month", "__new__"].includes(k))
    : [];

  const columns = [
    { title: "Month", dataIndex: "month", key: "month", width: 110 },
    ...metricKeys.map(metric => ({
      title: metric,
      dataIndex: metric,
      key: metric,
      align: "center",
      render: (oldVal, record) => {
        const newVal = record.__new__[metric];
        const changed =
          newVal !== undefined && newVal !== null && newVal !== oldVal;

        const displayOld = typeof oldVal === "object" ? JSON.stringify(oldVal) : oldVal ?? "-";
        const displayNew = typeof newVal === "object" ? JSON.stringify(newVal) : newVal;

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
    <Modal
      title="Review existing values"
      open={open}
      onCancel={onClose}
      maskClosable={false}
      width={1200}
      footer={[
        <Button key="back" onClick={onClose}>Back</Button>,
        <Button
          key="confirm"
          type="primary"
          style={{
            backgroundColor: theme.token.colorPrimary,
            borderColor: theme.token.colorPrimary,
          }}
          onClick={() => {
            onClose();
            onOverwrite();
          }}
        >
          Confirm Overwrite
        </Button>,
      ]}
    >
      <Alert
        type="warning"
        showIcon
        style={{ marginBottom: 12 }}
        message="Value(s) in green parentheses will replace the existing ones upon confirmation."
      />
      <Table
        size="small"
        dataSource={rows}
        columns={columns}
        pagination={{ pageSize: 5, hideOnSinglePage: true }}
        scroll={{ x: true, y: 360 }}
        bordered
      />
    </Modal>
  );
}

// Handles upload for single-file datasets (metrics / vulnerabilities)
// Integrates with useFileUpload() hook and UploadSummaryCard.jsx

import { Upload, Button, Spin } from "antd";
import { UploadOutlined, LoadingOutlined, InboxOutlined} from "@ant-design/icons";
import { useState } from "react";
import useFileUpload from "../hooks/useFileUpload";
import UploadSummaryCard from "./UploadSummaryCard";
import { theme } from "@/theme/themeConfig";

const { Dragger } = Upload; // Ant Design's upload component

export default function SingleFileUpload({ category }) {
  // `category`: either "metrics" or "vulnerabilities" -> determines which backend API endpoint to call inside the hook
  const [file, setFile] = useState(null);
  const { status, issues, fileInfo, handleUpload, setStatus } = useFileUpload(category);

  // Triggered when the backend detects a overwrite
  const onOverwrite = () => {
    handleUpload(file, { confirm: true, overwrite: true });
  };

  // Triggered when the backend detects confirm upload despite warnings
  const onConfirm = () => {
    handleUpload(file, { confirm: true });
  };

  return (
  <div style={{ marginTop: 20 }}>
    {/* 1. Show Dragger only if no upload or after replacement */}
    {status === null && (
      <Dragger
        beforeUpload={(f) => {
          setFile(f);
          return false;
        }}
        fileList={file ? [file] : []}
        onRemove={() => {
          setFile(null);
          setStatus(null);
        }}
        disabled={status === "uploading"}
        multiple={false}
        accept=".csv,.xlsx"
        style={{
          background: theme.token.colorBgLayout,
          borderRadius: 8,
          padding: "32px 0",
        }}
      >
        <p className="ant-upload-drag-icon">
          <InboxOutlined style={{ color: theme.token.colorPrimary, fontSize: 36 }} />
        </p>
        <p className="ant-upload-text">Drag & drop files here</p>
        <p className="ant-upload-hint">or click to browse files</p>
      </Dragger>
    )}

    {/* 2. Spinner while uploading/validating */}
    {status === "uploading" && (
      <div style={{ marginTop: 20, textAlign: "center" }}>
        <Spin
          spinning
          indicator={<LoadingOutlined style={{ fontSize: 24 }} spin />}
          tip="Validating and uploading file..."
        >
          <div style={{ height: 40 }} />
        </Spin>
      </div>
    )}

    {/* 3. Upload summary once backend returns (warnings/errors/success) */}
    {status && status !== "uploading" && status !== null && (
      <UploadSummaryCard
        status={status}
        issues={issues}
        fileInfo={fileInfo}
        onOverwrite={onOverwrite}
        onConfirm={onConfirm}
        onReplace={() => {
          // Reset everything → show Dragger again
          setFile(null);
          setStatus(null);
        }}
      />
    )}

    {/* 4. Upload button (only visible when file selected & before upload) */}
    {file && status === null && (
      <div style={{ marginTop: 16, textAlign: "center" }}>
        <Button
          type="primary"
          onClick={() => handleUpload(file)}
          icon={<UploadOutlined />}
          disabled={!file}
          style={{
            width: 180, 
            height: 40,
            fontSize: 15,
            display: "inline-flex",
            alignItems: "center",
            justifyContent: "center"
          }}
        >
          Upload
        </Button>
      </div>
    )}
  </div>
)
}

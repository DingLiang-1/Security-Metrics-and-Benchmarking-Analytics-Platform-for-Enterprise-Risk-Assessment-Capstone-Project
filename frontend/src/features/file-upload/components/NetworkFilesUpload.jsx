import React, { useState } from "react";
import { Steps, Upload, Button, Spin, App, message } from "antd";
import { UploadOutlined, LoadingOutlined, InboxOutlined } from "@ant-design/icons";
import UploadSummaryCard from "./UploadSummaryCard";
import { uploadNetworkPart, commitNetworkUpload } from "../api/file-upload.api";
import { theme } from "@/theme/themeConfig";

const { Dragger } = Upload;

/**
 * NetworkFilesUpload
 * -----------------------------------------------------------
 * Sequentially uploads four files required for network setup:
 *  1. Assets
 *  2. Assets Functional Dependencies
 *  3. Components
 *  4. Components Functional Dependencies
 *  5. Vulnerabilities
 *
 * Each step:
 *  - Accepts and validates one file.
 *  - Shows UploadSummaryCard for validation results.
 *  - Proceeds only after successful validation.
 * -----------------------------------------------------------
 */
export default function NetworkFilesUpload({ onUploadComplete }) {
  const [currentStep, setCurrentStep] = useState(0);
  const [file, setFile] = useState(null);
  const [status, setStatus] = useState(null); // "null" | "uploading" | "success" | "error" | "warnings" | "summary" | "done"
  const [issues, setIssues] = useState({ errors: [], warnings: [] });
  const [fileInfo, setFileInfo] = useState(null);
  const [uploadedFiles, setUploadedFiles] = useState([]);
  const [showFinalSummary, setShowFinalSummary] = useState(false);



  const steps = [
    { key: "assets", label: "Assets" },
    { key: "asset_functional_dependencies", label: "Asset Functional Dependencies" },
    { key: "components", label: "Components" },
    { key: "component_functional_dependencies", label: "Component Functional Dependencies" },
    { key: "vulnerabilities", label: "Vulnerabilities" },
  ];

  /** Handles upload and validation for the current step. */
  const handleUpload = async (f, opts = {}) => {
    setStatus("uploading");
    setIssues({ errors: [], warnings: [] });

    const formData = new FormData();
    formData.append("file", f);
    formData.append("step", steps[currentStep].key);

    try {
      const res = await uploadNetworkPart(formData); // sends the file to the backend endpoint, backend would return status: "pending" / "ready"

      //defensive check to prevent error
      if (!res || typeof res !== "object") {
        throw new Error("No valid JSON response received from backend");
      }
      // If not the last file yet
      if (res.status === "pending") {
        // Validation passed; proceed to next step
        setStatus("success");
        const newFileInfo = {
          filename: f.name,
          category: "network",
          type: steps[currentStep].label,
        };

        setFileInfo(newFileInfo);
        // keeping track to display in the end for confirmation
        setUploadedFiles((prev) => [...prev, newFileInfo]);
        setFile(null);
        if (onUploadComplete) onUploadComplete();
      
        // Move to next step after short delay
        setTimeout(() => {
          setStatus(null);
          setIssues({ errors: [], warnings: [] });
          setFileInfo(null);
          setCurrentStep((prev) => prev + 1);
        }, 800);
      } else if (res.status === "summary") {
        // Show the normal success card temporarily
          setStatus("success");
          const lastFileInfo = {
            filename: f.name,
            category: "network",
            type: steps[currentStep].label,
          };
          setFileInfo(lastFileInfo);

          // After delay, switch to full summary card
          const finalList = [...uploadedFiles, lastFileInfo];
          setUploadedFiles(finalList);

          setTimeout(() => {
            setStatus("summary");
            setFileInfo({
              category: "network",
              files: finalList,
            });
            setShowFinalSummary(true);
            setCurrentStep(steps.length);
            if (onUploadComplete) onUploadComplete();
          }, 800); 
               
      } else {
        throw new Error("Unexpected backend response");
      }
      return res 
    } catch (err) {
      // Handle backend or validation errors
      console.error("Upload failed:", err);
      const data = err.response?.data || {};
      const detail = data.detail || data;
      const errorsArray = Array.isArray(detail.errors)
        ? detail.errors
        : detail.errors
        ? [detail.errors]
        : detail.message
        ? [detail.message]
        : ["Upload failed"];

      setStatus("error");
      setIssues({ errors: errorsArray, warnings: [] });
      setFileInfo({
        filename: f.name,
        category: "network",
        type: steps[currentStep].label,
      });
    }
  };

  /** Resets the current step upload state (used when replacing a file). */
  const resetUpload = () => {
    setFile(null);
    setStatus(null);
    setIssues({ errors: [], warnings: [] });
    setFileInfo(null);
  };

  const resetAllState = () => {
    setCurrentStep(0);
    setFile(null);
    setStatus(null);
    setIssues({ errors: [], warnings: [] });
    setFileInfo(null);
    setUploadedFiles([]);
    setShowFinalSummary(false);
  };


  /** confirms upload as per normal for all steps, only trigger handle confirm commit when user has successfully uploaded all files. */
  const onConfirm = async () => {
    try {
      if (status === "summary") {
        // Final confirmation: commit all staged files
        await handleConfirmCommit();
      } else {
        // Normal confirmation: upload the current file
        await handleUpload(file, { confirm: true });
      }
    } catch (err) {
      console.error("Confirm upload failed:", err);
    }
  };
 
  /** Final confirmation after summary screen */
  const handleConfirmCommit = async () => {
    try {
      const res = await commitNetworkUpload();
      setStatus(res.status);
      await fetch("http://localhost:4000/file-upload/network-reset", {
        method: "POST",
        credentials: "include",
      });
    } catch (err) {
      console.error("Commit failed:", err);
      setStatus("commiterror");
      message.error("Failed to commit network data. Please try again.");
    }
  };

  return (

    <div style={{ marginTop: 20 }}>
      {/* Step indicator */}
      <div style={{ margin: "24px 0 16px" }}>
        <Steps
          current={currentStep}
          items={steps.map((s, i) => ({
            title: (
              <div
                style={{
                  whiteSpace: "normal",
                  textAlign: "center",
                  maxWidth: 180,// controls width per step box
                  lineHeight: 1.4,  
                }}
              >
                {s.label}
              </div>
            ),
            status: currentStep === i ? "process" : currentStep > i ? "finish" : "wait",
          }))}
        />
      </div>

      {/* Upload input for the current step */}
      {status === null && currentStep < steps.length && (
        <>
          <Dragger
            beforeUpload={(f) => {
              setFile(f);
              return false;
            }}
            fileList={file ? [file] : []}
            onRemove={() => setFile(null)}
            multiple={false}
            accept=".csv,.xlsx"
            disabled={status === "uploading"}
            style={{
              background: theme.token.colorBgLayout,
              borderRadius: 8,
              padding: "32px 0",
            }}
          >
            <p className="ant-upload-drag-icon">
              <InboxOutlined style={{ color: theme.token.colorPrimary, fontSize: 36 }} />
            </p>
            <p className="ant-upload-text">
              Upload the {steps[currentStep].label} file
            </p>
            <p className="ant-upload-hint">or click to browse</p>
          </Dragger>

          {file && (
            <div style={{ marginTop: 16, textAlign: "center" }}>
              <Button
                type="primary"
                icon={<UploadOutlined />}
                onClick={() => handleUpload(file)}
              >
                Upload
              </Button>
            </div>
          )}
        </>
      )}

      {/* Upload in progress */}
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

      {/* Validation results for current step */}
      {status && status !== "uploading" && (
        <UploadSummaryCard
          status={status}
          issues={issues}
          fileInfo={
            status === "summary"
              ? { category: "network", files: uploadedFiles }
              : fileInfo
          }
          onConfirm={onConfirm}
          onReplace={resetUpload}
        />
      )}
    </div>
  );
}

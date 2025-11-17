// Handles single-file upload logic (metrics / vulnerabilities)
// Reusable React hook

import { useState } from "react";
import {uploadMetrics, uploadVulnerabilities} from "../api/file-upload.api";

export default function useFileUpload(category) {
  const [status, setStatus] = useState(null); // current file upload status: idle | uploading | success | warnings | error | conflict
  const [issues, setIssues] = useState({ errors: [], warnings: [] }); // stores backend validation issues including errors + warnings
  const [fileInfo, setFileInfo] = useState(null); // stores metadata about uploaded file (e.g. rows, filename)

  // Main upload handler
  // Called when user clicks "Upload" or "Confirm Upload"
  // Converts the file into FormData and calls the correct API function (metrics / vulnerabilities)
  const handleUpload = async (file, opts = {}) => {
    setStatus("uploading");
    setIssues({ errors: [], warnings: [] });

    const formData = new FormData();
    formData.append("file", file);

    try {
        const apiCall =
            category === "metrics" ? uploadMetrics : uploadVulnerabilities;
        const res = await apiCall(formData, opts); // either to upload metrics / vulnerabilities file
        
        //-- Handles backend responses
        // 1. Pending confirmation (warnings only) - FIle is valid but has warnings
        if (res.status === "pending_confirmation") {
            setStatus("warnings");
            setIssues({ warnings: res.warnings, errors: [] });
            setFileInfo({
                filename: file.name,
            });
            return;
        }

        // 2. Successful upload or overwrite success
        if (res.status === "overwrite_success") {
            setStatus("success");
            setFileInfo({
                filename: file.name,
                dates: res.overwritten_months || res.metrics_dates_available,
                message: res.message
            });
            setIssues({ warnings: res.warnings || [], errors: []})
            return;
        }

        if (res.status === "upload_success" || res.success) {
            setStatus("success");
            setFileInfo({
                filename: file.name,
                category: category,
                dates: res.metrics_dates_available,
            });
            setIssues({ warnings: res.warnings || [], errors: [] }); // If there were soft warnings but upload completed, they're still displayed below.
            return; 
        }

    } catch (err) {
        const data = err.response?.data || {};
        const detail = data.detail || data; // normalise shape

        // 3. Conflict (overwrite required)
        if (data.status === "conflict") {
        setStatus("conflict");
        setIssues({
          errors: [data.message],
          existingValues: data.existing_values || {},
          newValues: data.new_values || {},
          months: data.existing_months || [],
        });
        setFileInfo({
            filename: file.name,
            category,
        });
        return;
        }
        
        // 4. Errors
        const errorsArray = Array.isArray(detail.errors)
            ? detail.errors
            : detail.errors
            ? [detail.errors]
            : detail.message
            ? [detail.message]
            : ["Upload failed"];

        const warningsArray = Array.isArray(detail.warnings)
            ? detail.warnings
            : Array.isArray(data.warnings)
            ? data.warnings
            : [];

        setStatus("error");
        setIssues({
            errors: errorsArray,
            warnings: warningsArray,
        });

        setFileInfo({
            filename: file.name,
            category,
        });
        }
    };

    return { status, issues, fileInfo, handleUpload, setStatus };
}
import { http } from "@/app/lib/http"; 
// -- Upload metrics file
// Handles: 1) soft warnings 2) overwrite 3) success
export const uploadMetrics = (formData, options = {}) => {

  const params = {};
  if (options.overwrite) params.overwrite = "true";
  if (options.confirm)   params.confirm   = "true";

  return http
    .post("/file-upload/metrics", formData, { params })
    .then((res) => res.data);
};

// -- Upload vulnerabilities file
export const uploadVulnerabilities = (formData) => {
  return http
    .post("/file-upload/vulnerabilities", formData)
    .then((res) => res.data);
};

// -- Upload one of the 5 network dataset parts
export const uploadNetworkPart = (formData) => {
  return http
    .post("/file-upload/network-step", formData, { withCredentials: true })
    .then((res) => res.data);
};

// -- Commit full batch when upload is done
export const commitNetworkUpload = () => {
  const formData = new FormData();
  return http
    .post("/file-upload/network-commit", formData, { withCredentials: true })
    .then((res) => res.data);
};

// This component provides a dropdown menu for selecting the dataset category
// that the user wants to upload (Metrics / Vulnerabilities / Infrastructure Network).
// It passes the selected value up to the parent Page.js via the onChange() callback.

import { Select, Typography } from "antd";
const { Text } = Typography;

// value: the currently selected category (controlled by the parent page)
// onChange: a callback function that updates the parent's state when the user selects something new
export default function UploadCategorySelector({ value, onChange }) {
  return (
    <div
      style={{
        display: "flex",
        flexDirection: "column", // stack text above dropdown
        alignItems: "flex-start",
        gap: 6,
        flexWrap: "wrap",
      }}
    >
      <Text strong style={{ fontSize: 15 }}>
        Please select a file category:
      </Text>
      <Select
        value={value}
        onChange={onChange}
        style={{
          width: 260, 
        }}
        size="middle" 
        options={[
          { value: "metrics", label: "Metrics" },
          { value: "vulnerabilities", label: "Vulnerabilities" },
          { value: "network", label: "Infrastructure Network" },
        ]}
      />
    </div>
  );
}
// src/theme/themeConfig.js

export const theme = {
  token: {
    colorDefault: "#000",
    colorPrimary: "#1677ff",
    colorError: "#ff4d4f",          
    colorWarning: "#faad14",           
    colorTextSecondary: "#595959",
    colorTextHeading: "#262626",
    colorBorder: "#e0e0e0",
    colorBgContainer: "#ffffff",
    colorBgLayout: "#fafafa",
    borderRadius: 12,
    fontSize: 14,

    // Success
    colorTextSuccess: "#389e0d",     
    colorBgSuccess: "#f6ffed",
    colorBorderSuccess: "#b7eb8f",

    // Failed
    colorTextFailed: "#cf1322",
    colorBgFailed: "#fff1f0",
    colorBorderFailed: "#ffa39e"
  },
  
  components: {
    Button: {
      colorPrimary: "#1677ff",
      colorBgContainerDisabled: "#d9d9d9",
      colorTextDisabled: "#ffffff",
      borderRadius: 8,
      controlHeight: 44,
      fontSize: 15,
    },
  },
};

export default theme;

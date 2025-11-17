"use client";

import React, { useMemo, useState } from "react";
import { Layout, Menu, Button, theme, Popconfirm } from "antd";
import {
  MenuOutlined,
  HomeOutlined,
  AppstoreOutlined,
  UploadOutlined,
  LogoutOutlined,
} from "@ant-design/icons";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useAuth } from "@/features/auth/hooks/AuthProvider";

const { Sider, Header, Content } = Layout;

const SIDEBAR_BLUE = "#001529";

// Keep a stable source for items (outside the component)
const MENU_ITEMS = [
  { key: "/dashboard", icon: <HomeOutlined />, label: <Link href="/dashboard">Dashboard</Link> },
  { key: "/vulnerability-risk-assessment", icon: <AppstoreOutlined />, label: <Link href="/vulnerability-risk-assessment">Asset & Vulnerability</Link> },
  { key: "/file-upload", icon: <UploadOutlined />, label: <Link href="/file-upload">File Upload</Link> },
];

export default function SidebarMenu({ children }) {
  const [collapsed, setCollapsed] = useState(false);
  const pathname = usePathname() || "/";
  const { token } = theme.useToken();
  const { user, logout } = useAuth();

  const menuItems = MENU_ITEMS;

  const selectedKey = useMemo(() => {
    const keys = menuItems.map((i) => i.key);
    const match =
      keys
        .filter((k) => pathname === k || pathname.startsWith(`${k}/`))
        .sort((a, b) => b.length - a.length)[0] || "";
    return match;
  }, [pathname, menuItems]);

  return (
    <Layout style={{ minHeight: "100vh" }}>
      {/* --- Sidebar --- */}
      <Sider
        collapsible
        collapsed={collapsed}
        onCollapse={setCollapsed}
        width={230}
        style={{
          background: SIDEBAR_BLUE,
          position: "fixed",
          left: 0,
          top: 0,
          bottom: 0,
          zIndex: 100,
        }}
      >
        <div
          style={{
            height: 64,
            margin: 16,
            color: "#fff",
            fontWeight: 700,
            textAlign: "center",
            lineHeight: "64px",
            fontSize: collapsed ? 16 : 20,
          }}
        >
          {collapsed ? "CS" : "CyberSec"}
        </div>

        <Menu
          theme="dark"
          mode="inline"
          selectedKeys={[selectedKey]}
          items={menuItems}
          style={{ background: "inherit" }}
        />
      </Sider>

      {/* --- Main Layout (Header + Content) --- */}
      <Layout
        style={{
          marginLeft: collapsed ? 80 : 230,
          transition: "all 0.2s ease",
          minHeight: "100vh",
          background: "#f5f5f5",
        }}
      >
        {/* --- Header --- */}
        <Header
          style={{
            background: "#fff",
            padding: "0 24px",
            height: 64,
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            position: "sticky",
            top: 0,
            zIndex: 10,
            borderBottom: "1px solid #f0f0f0",
          }}
        >
          <Button
            type="text"
            icon={<MenuOutlined />}
            onClick={() => setCollapsed(!collapsed)}
            style={{ fontSize: 18 }}
          />
          <div style={{ fontWeight: 600 }}>Cybersecurity Posture Dashboard</div>

          {/* Right: user + sign out */}
          <div style={{ display: "flex", alignItems: "center", gap: 20 }}>
            <span style={{ color: "#000000" }}>
              {user?.userId ? `Welcome, ${user.userId}` : "Welcome"}
            </span>

            <Popconfirm
              title="Sign out?"
              description="You’ll need to sign in again to continue."
              okText="Sign out"
              cancelText="Cancel"
              onConfirm={logout}
              okButtonProps={{ style: { background: SIDEBAR_BLUE, borderColor: SIDEBAR_BLUE } }}
            >
              <Button
                icon={<LogoutOutlined />}
                type="default"
                ghost
                style={{ borderColor: SIDEBAR_BLUE, color: SIDEBAR_BLUE }}
              >
                Sign Out
              </Button>
            </Popconfirm>
          </div>
        </Header>

        {/* --- Content --- */}
        <Content
          style={{
            margin: "24px",
            padding: "24px",
            background: token.colorBgContainer,
            borderRadius: 12,
          }}
        >
          {children}
        </Content>
      </Layout>
    </Layout>
  );
}
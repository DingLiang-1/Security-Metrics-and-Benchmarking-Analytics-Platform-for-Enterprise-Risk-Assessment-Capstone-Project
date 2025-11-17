import { Geist, Geist_Mono } from "next/font/google";
import "antd/dist/reset.css";
import "./globals.css";
import AuthProvider from "@/features/auth/hooks/AuthProvider";
import SideBarMenu from "./components/sidebar";

import ClientShell from "./ClientShell";

import { GlobalAlertProvider } from "@/shared/global-alert/hooks/GlobalAlertProvider";
import GlobalAlert from "@/shared/global-alert/components/GlobalAlert";

import { GlobalLoadingProvider } from "@/shared/global-loading/hooks/GlobalLoadingProvider";
import GlobalLoadingSpinner from "@/shared/global-loading/components/GlobalLoadingSpinner";

import '@ant-design/v5-patch-for-react-19';

// --- Fonts (Next.js built-in font optimization)
const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

export const metadata = {
  title: "Cybersecurity Dashboard",
  description: "Cyber posture and risk visualisation platform",
};

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body className={`${geistSans.variable} ${geistMono.variable}`}>
        <GlobalLoadingProvider>
          <GlobalAlertProvider>
            <GlobalLoadingSpinner />
            <GlobalAlert />
            <AuthProvider>
              {/* Decide sidebar at runtime based on pathname */}
              <ClientShell>{children}</ClientShell>
            </AuthProvider>
          </GlobalAlertProvider>
        </GlobalLoadingProvider>
      </body>
    </html>
  );
}

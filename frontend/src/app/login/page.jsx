"use client";
import Link from "next/link";
import AuthenticationCard from "@/features/auth/components/AuthenticationCard";

export default function LoginPage() {
  return (
    <div
      style={{
        display: "flex",
        minHeight: "100vh",
        backgroundColor: "#fff",
      }}
    >
      {/* LEFT: Brand / Marketing Panel */}
      <div
        style={{
          flex: 1,
          background: "linear-gradient(135deg, #001529 0%, #574bff 100%)",
          color: "white",
          display: "flex",
          flexDirection: "column",
          justifyContent: "center",
          padding: "64px 72px",
          position: "relative",
        }}
      >
        <div style={{ maxWidth: 420, marginLeft: 20 }}>
          <h1
            style={{
              fontSize: 48,
              fontWeight: 800,
              marginBottom: 16,
              lineHeight: 1.1,
            }}
          >
            CyberSec Portal <span style={{ fontSize: 44 }}></span>
          </h1>
          <p style={{ fontSize: 18, lineHeight: 1.6, opacity: 0.9 }}>
            Track your organisation's cybersecurity posture.  
            Visualise risks, detect vulnerabilities early and strengthen  
            your resilience strategy with powerful analytics.
          </p>
        </div>

        <footer
          style={{
            position: "absolute",
            bottom: 24,
            left: 72,
            fontSize: 14,
            opacity: 0.7,
          }}
        >
          © 2025 CyberSec Dashboard. All rights reserved.
        </footer>
      </div>

      {/* RIGHT: Auth Card */}
      <div
        style={{
          flex: 1,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          background: "#ffffff",
          padding: "48px 32px",
        }}
      >
        <div style={{ width: "100%", maxWidth: 420 }}>

          <AuthenticationCard />

          {/* bottom link row */}
          <div
            style={{
              marginTop: 16,
              textAlign: "center",
              fontSize: 14,
              color: "#595959",
            }}
          >
            Forgot your password?{" "}
            <Link
              href="/forgot-password"
              style={{
                color: "#001529",
                fontWeight: 600,
                textDecoration: "none",
              }}
              onMouseEnter={(e) =>
                (e.currentTarget.style.textDecoration = "underline")
              }
              onMouseLeave={(e) =>
                (e.currentTarget.style.textDecoration = "none")
              }
            >
              Click here.
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
}

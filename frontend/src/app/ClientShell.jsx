"use client"; 
// Marks this file as a client component in Next.js 13+ (required for hooks like useState/useEffect)

import { useMemo, useState, useEffect } from "react";
import { usePathname } from "next/navigation";
import SideBarMenu from "./components/sidebar";

// Routes where the sidebar should be hidden (like login or password pages)
const HIDE_SIDEBAR_ON = [
    "/login",
    "/forgot-password",
    "/reset-password",
    "/change-password",
];

// Helper function that checks if the current route matches one of the paths above
function shouldHideSidebar(pathname) {
    return HIDE_SIDEBAR_ON.some(
        (p) => pathname === p || pathname.startsWith(p + "/")
    );
}

export default function ClientShell({ children }) {
  const pathname = usePathname();   // Hook to get the current URL path in Next.js
  const [hydrated, setHydrated] = useState(false);  // Track whether client hydration is complete

  // --- Wait for Next.js hydration to finish before showing UI
  // This prevents visual flicker between server-rendered and client-rendered output
  useEffect(() => {
    setHydrated(true);
  }, []); // empty dependency array

  // Compute whether to hide sidebar based on the current path
  const hide = useMemo(() => shouldHideSidebar(pathname || "/"), [pathname]);

  // --- While waiting for hydration, show a loading screen
  if (!hydrated) {
    return (
      <div
        style={{
          backgroundColor: "#f5f7fa",  // light background (same as dashboard theme)
          display: "flex",
          height: "100vh",
          alignItems: "center",
          justifyContent: "center",
          color: "black",       
        }}
      >
        Loading...
       </div>
     
    );
  }

  // --- Once hydrated:
  // If current path is a page where the sidebar should be hidden, just render children directly.
  if (hide) {
    return <>{children}</>;
  }

  // --- Otherwise, wrap children with the sidebar layout
  return <SideBarMenu>{children}</SideBarMenu>;
}

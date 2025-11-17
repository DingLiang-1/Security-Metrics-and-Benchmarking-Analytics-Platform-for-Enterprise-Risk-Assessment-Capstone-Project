// components/GlobalLoading.jsx
"use client";

import React from "react";
import { Spin } from "antd";
import { useGlobalLoading } from "@/shared/global-loading/hooks/GlobalLoadingProvider"; // adjust import
import styles from "@/shared/global-loading/GlobalLoading.module.css";

export default function GlobalLoadingSpinner() {
    const { isLoading, isOpaque } = useGlobalLoading();
    if (!isLoading) return null;

    return (
        <div
            className={`${styles.overlay} ${isOpaque ? styles.opaque : styles.transparent
                }`}
        >
            <Spin size="large" />
        </div>
    );
}

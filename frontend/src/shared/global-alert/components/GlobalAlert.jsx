"use client";
import React from "react";
import { Modal, Button } from "antd";
import { CheckCircleOutlined, InfoCircleOutlined, WarningOutlined, CloseCircleOutlined } from "@ant-design/icons";
import { useGlobalAlert } from "@/shared/global-alert/hooks/GlobalAlertProvider";
import styles from "@/shared/global-alert/GlobalAlert.module.css";

const iconMap = {
    success: <CheckCircleOutlined className={`${styles.icon} ${styles.successIcon}`} />,
    info: <InfoCircleOutlined className={`${styles.icon} ${styles.infoIcon}`} />,
    warning: <WarningOutlined className={`${styles.icon} ${styles.warningIcon}`} />,
    error: <CloseCircleOutlined className={`${styles.icon} ${styles.errorIcon}`} />,
};

const GlobalAlert = () => {
    const { globalAlertOpen, closeGlobalAlert, globalAlertState } = useGlobalAlert();


    const handleContinue = () => {
        closeGlobalAlert();
        if (globalAlertState.continueAction) globalAlertState.continueAction();
    };

    const handleCancel = () => {
        closeGlobalAlert();
        if (globalAlertState.cancelAction) globalAlertState.cancelAction();
    };


    return (
        <Modal
            open={globalAlertOpen}
            onCancel={handleCancel}
            footer={null}
            centered
            closable={false}
            maskClosable={false}
            width={500}
            className={`${styles.customAlertModal} ${styles[globalAlertState.type]}`}
        >
            <div className={`${styles.customAlertContainer}`}>
                <div className={styles.alertHeader}>
                    {iconMap[globalAlertState.type]}
                    <h2 className={styles.customAlertTitle}>{globalAlertState.title || "Alert"}</h2>
                </div>

                <div className={styles.customAlertDescription}>
                    <p>{globalAlertState.description}</p>
                </div>

                <div className={styles.customAlertButtons}>
                    {globalAlertState.cancel && (
                        <Button onClick={handleCancel} className={`${styles.alertBtn} ${styles.cancelBtn}`}>
                            {globalAlertState.cancelLabel || "Cancel"}
                        </Button>
                    )}
                    <Button onClick={handleContinue} className={`${styles.alertBtn} ${styles.continueBtn}`}>
                        {globalAlertState.continueLabel || "Continue"}
                    </Button>
                </div>
            </div>
        </Modal>

    );
};

export default GlobalAlert;

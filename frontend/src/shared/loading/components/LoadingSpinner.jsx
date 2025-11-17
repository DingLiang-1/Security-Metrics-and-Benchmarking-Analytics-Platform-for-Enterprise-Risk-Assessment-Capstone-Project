"use client";
import React from 'react';
import { Loading } from 'antd';
import { useLoading } from '@/shared/loading/hooks/LoadingProvider';

const LoadingSpinner = () => {
    const { isLoading } = useLoading();

    return (
        <Modal
            open={alertOpen}
            onCancel={handleCancel}
            footer={null}
            centered
            closable={false} // Disable top-right close button
            width={500} // Fixed width
            maskClosable={false} // Prevent closing on background click
            className="custom-alert-modal"
        >
            <div className="custom-alert-container">
                {/* Alert Title */}
                <h2 className="custom-alert-title">{alertState.title}</h2>

                {/* Scrollable Description Section */}
                <div className="custom-alert-description">
                    <p>{alertState.description}</p>
                </div>

                {/* Fixed Bottom-Right Buttons */}
                <div className="custom-alert-buttons">
                    {alertState.cancel && (
                        <Button onClick={handleCancel} type="default">
                            {alertState.cancelLabel || "Cancel"}
                        </Button>
                    )}
                    {alertState.continue && (
                        <Button
                            onClick={handleContinue}
                            type="primary"
                            style={{ marginLeft: 10 }}
                        >
                            {alertState.continueLabel || "Continue"}
                        </Button>
                    )}
                </div>
            </div>
        </Modal>
    );
};

export default CustomAlert;



"use client";

import React, { createContext, useContext, useReducer, useState } from "react";

const GlobalAlertContext = createContext(null);

export const GlobalAlertProvider = ({ children }) => {

    // State hook to track whether the alert dialog is currently open or closed
    const [globalAlertOpen, setGlobalAlertOpen] = useState(false);

    const globalAlertReducer = (state, action) => {
        switch (action.type) {
            case 'OPEN_ALERT':
                return action.alertDetails
            case 'CLOSE_ALERT':
                return {
                    title: '',
                    description: '',
                    continue: false,
                    continueLabel: null,
                    continueAction: null,
                    cancel: false,
                    cancelLabel: null,
                    cancelAction: null,
                    type : "info", 
                }
            default:
                return state
        }
    };

    const [globalAlertState, globalAlertDispatch] = useReducer(globalAlertReducer,
        {
            description: '',
            title: '',
            continue: false,
            continueLabel: null,
            continueAction: null,
            cancel: false,
            cancelLabel: null,
            cancelAction: null,
            type : "info",
        }
    );
   
    const openGlobalAlert = (alertDetails) => {
        setGlobalAlertOpen(true);
        globalAlertDispatch({ 'type': "OPEN_ALERT", 'alertDetails': alertDetails });
    };

    const closeGlobalAlert = () => {
        setGlobalAlertOpen(false);
        globalAlertDispatch({ 'type': "CLOSE_ALERT", 'alertDetails': null });
    };

    return (
        <GlobalAlertContext.Provider value={{
            globalAlertOpen,
            openGlobalAlert,
            closeGlobalAlert,
            globalAlertState
        }} >
            {children}
        </GlobalAlertContext.Provider>
    );
};

export const useGlobalAlert = () => {
    const context = useContext(GlobalAlertContext);
    if (!context) {
        throw new Error("useGlobalAlert must be used within an GlobalAlertProvider");
    }
    return context;
};
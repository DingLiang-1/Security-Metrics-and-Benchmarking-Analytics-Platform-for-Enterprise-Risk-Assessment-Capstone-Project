"use client";
import React, { createContext, useContext, useState } from "react";

const GlobalLoadingContext = createContext(null);

export const GlobalLoadingProvider = ({ children }) => {

    // State hook to track whether the alert dialog is currently open or closed
    const [isLoading, setIsLoading] = useState(false);    
    const [isOpaque, setIsOpaque] = useState(false);    
    
    const openGlobalLoadingSpinner= (isOpaque = false) => {
        setIsLoading(true);
        setIsOpaque(isOpaque);
    };

    const closeGlobalLoadingSpinner = () => {
        setIsLoading(false);
    };

    return (
        <GlobalLoadingContext.Provider value={{
            isLoading,
            isOpaque,
            openGlobalLoadingSpinner,
            closeGlobalLoadingSpinner
        }} >
            {children}
        </GlobalLoadingContext.Provider>
    );
};

export const useGlobalLoading = () => {
    const context = useContext(GlobalLoadingContext);
    if (!context) {
        throw new Error("useGlobalLoading must be used within a GlobalLoading Provider");
    }
    return context;
};
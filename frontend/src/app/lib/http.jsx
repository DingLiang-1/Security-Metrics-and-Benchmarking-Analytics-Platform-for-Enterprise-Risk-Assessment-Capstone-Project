import axios from "axios";
import { API_BASE_URL } from "@/config";

export const http = axios.create({
    baseURL: API_BASE_URL,
    withCredentials: true, // allow sending/receiving refresh cookies
});

// ---- helpers ----
function getAuthUser() {
    if (typeof window === "undefined") return null;
    const raw = localStorage.getItem("authUser");
    if (!raw) return null;
    try { return JSON.parse(raw); } catch { return null; }
}

function setAuthUser(next) {
    if (typeof window === "undefined") return;
    localStorage.setItem("authUser", JSON.stringify(next));
}

// Attach Authorization header from localStorage (client only)
http.interceptors.request.use((config) => {
    const auth = getAuthUser();
    if (auth?.token) {
        config.headers.Authorization = `Bearer ${auth.token}`;
    }
    return config;
});

// ---- refresh flow (single flight + queue) ----
let _installed401 = false;
let _isRefreshing = false;
let _refreshPromise = null;
const _refreshSubscribers = [];

function subscribeTokenRefresh(cb) {
    _refreshSubscribers.push(cb);
}
function onRefreshed(token) {
    _refreshSubscribers.forEach((cb) => cb(token));
    _refreshSubscribers.length = 0;
}

// Call refresh endpoint using a *bare* axios instance to avoid interceptor loops
async function refreshAccessToken() {
    const res = await axios.post(`${API_BASE_URL}/auth/refresh`, null, {
        withCredentials: true,
    });
    const newToken = res?.data?.accessToken || res?.data?.jwtToken;
    if (!newToken) throw new Error("No access token returned from /auth/refresh");
    const current = getAuthUser() || {};
    const next = { ...current, token: newToken };
    setAuthUser(next);
    // also update default header for subsequent requests
    http.defaults.headers.common.Authorization = `Bearer ${newToken}`;
    return newToken;
}

// Make installing the 401 handler safe to call once
export function install401Redirect(onLogout) {
    if (_installed401) return;

    http.interceptors.response.use(
        (res) => res,
        async (err) => {
            const status = err?.response?.status;
            const original = err?.config;

            // If no response or no config, just bubble up
            if (!status || !original) return Promise.reject(err);

            // Already retried once? bubble up
            if (original._retry) return Promise.reject(err);

            // Only handle 401 (unauthorized)
            if (status !== 401) return Promise.reject(err);

            // Mark as retried to avoid infinite loops
            original._retry = true;

            try {
                // If a refresh is already in progress, wait for it, then retry
                if (_isRefreshing) {
                    return new Promise((resolve, reject) => {
                        subscribeTokenRefresh((newToken) => {
                            if (!newToken) return reject(err);
                            original.headers.Authorization = `Bearer ${newToken}`;
                            resolve(http(original));
                        });
                    });
                }

                // Start a single refresh "flight"
                _isRefreshing = true;
                _refreshPromise = refreshAccessToken();

                const newToken = await _refreshPromise;
                onRefreshed(newToken);
                _isRefreshing = false;
                _refreshPromise = null;

                // Retry original request with fresh token
                original.headers.Authorization = `Bearer ${newToken}`;
                return http(original);
            } catch (e) {
                // Refresh failed: clean up + logout
                _isRefreshing = false;
                _refreshPromise = null;
                onRefreshed(null); // release any waiters with a null signal

                if (typeof window !== "undefined") {
                    localStorage.removeItem("authUser");
                }
                if (typeof onLogout === "function") onLogout();

                return Promise.reject(err);
            }
        }
    );

    _installed401 = true;
}

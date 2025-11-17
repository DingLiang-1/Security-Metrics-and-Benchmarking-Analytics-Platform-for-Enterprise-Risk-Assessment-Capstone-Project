/**
 * @typedef {"loading" | "auth" | "unauth"} AuthState
 */

/**
 * @typedef {Object} AuthUser
 * @property {string} userId
 * @property {string} token
 * @property {string} [name]
 * @property {string} [role]
 */

/**
 * @typedef {Object} LoginUserResponse
 * @property {string} accessToken  // normalized from backend's { jwtToken }
 * @property {"active" | "pending" | "admin"} [userStatus]
 */

/**
 * @typedef {Object} AuthContextType
 * @property {AuthState} isAuthenticated
 * @property {AuthUser | null} user
 * @property {(userId: string, password: string) => Promise<void>} login
 * @property {() => void} logout
 * @property {() => Promise<void>} checkTokenExpired
 * @property {(newPassword: string) => Promise<void>} resetUserPassword
 */

// This file provides types via JSDoc only; no runtime exports are needed.

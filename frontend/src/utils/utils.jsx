
/**
 * Utility function to retrieve data stored in browser localStorage by key
 * Parses JSON data and returns the object associated with the provided key
 */
export const getDataFromLocalStorage = (key) => {
    const data = JSON.parse(localStorage.getItem(key));
    return data
}

/**
 * Utility function to store an object in browser localStorage with a specified key
 * Serializes the data object to JSON string before storing
 */
export const storeInLocalStorage = (key, data) => {
    localStorage.setItem(key, JSON.stringify(data));
}

/**
 * Utility function to remove data from browser localStorage by key
 * Completely removes the key-value pair from localStorage
 */
export const removeFromLocalStorage = (key) => {
    localStorage.removeItem(key);
}


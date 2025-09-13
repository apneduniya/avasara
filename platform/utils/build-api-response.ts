import { ApiResponse } from "@/types/api";


/**
 * Create a response object for the API
 * @param success - Whether the request was successful
 * @param data - The data to return
 * @param message - A message to return
 * @param error - An error message to return
 */
export function buildApiResponse<T>({success, data, message, error}: {success: boolean, data?: T, message?: string, error?: string}): ApiResponse<T> {
    const response: ApiResponse<T> = { success };

    if (data !== undefined) {
        response.data = data;
    }
    if (error !== undefined) {
        response.error = error;
    }
    if (message !== undefined) {
        response.message = message;
    }

    return response;
}

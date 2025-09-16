import axios from "axios";

import { AxiosError, AxiosResponse } from "axios";
import { ApiResponse, IApiCallParams } from "@/types/api";


if (!process.env.NEXT_PUBLIC_API_BASE_URL) {
    throw new Error("NEXT_PUBLIC_API_BASE_URL is not set");
}

// Create an Axios instance for reuse
const apiClient = axios.create({
    baseURL: process.env.NEXT_PUBLIC_API_BASE_URL,
    timeout: 7000, // Adjust timeout as needed
    headers: {
        "Content-Type": "application/json",
    },
});

/**
 * Make an API request to avasara server/backend using the apiClient
 * 
 * @param method 
 * @param endpoint 
 * @param data
 * @returns 
 */
export async function callBackendApi<T>(params: IApiCallParams): Promise<ApiResponse<T>> {

    return apiClient({
        method: params.method,
        url: params.endpoint,
        ...(params.data !== undefined ? { data: params.data } : {}),
        ...(params.params !== undefined ? { params: params.params } : {}),
    })
        .then((res: AxiosResponse) => {
            if (res.data === undefined || res.data === null) {
                throw new Error('Empty response data received from server');
            }
            return res.data as ApiResponse<T>;
        })
        .catch((err: AxiosError) => {
            if (err.response) {
                /* 
                  The request was made and the server responded with a status code
                  that falls out of the range of 2xx
                */
                throw err.response.data;
            } else if (err.request) {
                // Client never received a response, or request never left
                throw new Error("Network error: Unable to connect to server");
            } else {
                // Something happened in setting up the request that triggered an Error
                throw new Error(`${err.message}`);
            }
        });
}

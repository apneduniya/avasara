import axios, { AxiosError, AxiosResponse } from "axios";
import { ApiResponse, IApiCallParams } from "@/types/api";

if (!process.env.NEXT_PUBLIC_API_BASE_URL) {
  throw new Error("NEXT_PUBLIC_API_BASE_URL is not set");
}

// Create an Axios instance for reuse
const apiClient = axios.create({
  baseURL: process.env.NEXT_PUBLIC_API_BASE_URL,
  timeout: 30000, // 30 seconds - increased for opportunities endpoints that do ranking/filtering
  headers: {
    "Content-Type": "application/json",
  },
  withCredentials: true, // Include cookies in cross-origin requests
  maxRedirects: 5, // Follow redirects automatically (axios default, but explicit for clarity)
});

// Add request interceptor to include session data in headers
apiClient.interceptors.request.use(
  async (config) => {
    try {
      // Get session token from server-side API route
      // Better-auth stores tokens in HTTP-only cookies, so we need to get it server-side
      const origin =
        typeof window !== "undefined" ? window.location.origin : "";
      const tokenResponse = await fetch(
        `${origin}/api/auth/get-session-token`,
        {
          method: "GET",
          credentials: "include", // Include cookies
          cache: "no-store",
        },
      );

      if (tokenResponse.ok) {
        const tokenData = await tokenResponse.json();

        if (tokenData.token) {
          config.headers.Authorization = `Bearer ${tokenData.token}`;
        }

        if (tokenData.userId) {
          config.headers["X-User-ID"] = tokenData.userId;
        }
      }
    } catch (error) {
      // If session fetch fails, continue without auth headers
      // Backend will handle authentication failure
      console.debug("Failed to get session token for API request:", error);
    }

    return config;
  },
  (error) => {
    return Promise.reject(error);
  },
);

/**
 * Make an API request to avasara server/backend using the apiClient
 *
 * @param method
 * @param endpoint
 * @param data
 * @returns
 */
export async function callBackendApi<T>(
  params: IApiCallParams,
  signal?: AbortSignal,
): Promise<ApiResponse<T>> {
  return apiClient({
    method: params.method,
    url: params.endpoint,
    signal, // Support React Query cancellation
    ...(params.data !== undefined ? { data: params.data } : {}),
    ...(params.params !== undefined ? { params: params.params } : {}),
  })
    .then((res: AxiosResponse) => {
      if (res.data === undefined || res.data === null) {
        throw new Error("Empty response data received from server");
      }
      return res.data as ApiResponse<T>;
    })
    .catch((err: AxiosError) => {
      // Don't throw error if request was cancelled (React Query cleanup)
      if (axios.isCancel(err) || err.code === 'ERR_CANCELED') {
        throw new Error("Request was cancelled");
      }
      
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

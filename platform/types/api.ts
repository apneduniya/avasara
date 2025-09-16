import { BackendApiEndpoint } from "@/data/backend-api-endpoints";
import { Method } from "axios";


export type ApiResponse<T = null> = {
    success: boolean;
    message?: string;
    data?: T;
    error?: string;
}


export interface IApiCallParams {
    method: Method;
    endpoint: string | BackendApiEndpoint;
    data?: object;
    params?: Record<string, string | number | boolean | string[] | number[] | boolean[]>;
}


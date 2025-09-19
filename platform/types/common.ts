

export interface IPlatformLogo {
    name: string;
    logo: string;
    description: string;
}


export interface PageResponse<T> {
    data: T[];
    total_pages?: number;
    total_count: number;
    page_size: number;
}


export interface IPaginationParams {
    page?: number;
    size?: number;
    sort?: string;
    direction?: "ASC" | "DESC";
}



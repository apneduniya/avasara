import { IPlatformLogo } from "@/types/common";


export interface IOpportunity {
    id: number;
    created_at: string;
    updated_at: string;
    title: string;
    description: string;
    platform_name: string;
    deadline: string;
    key_skills: string[];
    opportunity_type: string;
    location: string;
    compensation: string;
    know_more_link: string;
    platform_id: string;
    platform_logo: IPlatformLogo;
}



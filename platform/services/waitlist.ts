import { ApiResponse } from "@/types/api";
import { buildApiResponse } from "@/utils/build-api-response";


export class WaitlistService {

    async joinWaitlist(email: string): Promise<ApiResponse> {
        // const response = await fetch("/api/waitlist-user", {
        //     method: "POST",
        //     body: JSON.stringify({ email }),
        // });

        // const data: ApiResponse = await response.json();

        // if (!response.ok) {
        //     return buildApiResponse({ success: false, error: data.error });
        // }
        console.log("email", email);

        const mockData: ApiResponse = {
            success: true,
            message: "User added to waitlist",
        };

        return buildApiResponse({ success: mockData.success, message: mockData.message });
    }
}



import { z } from "zod";


export const InviteCodeSchema = z.object({
    inviteCode: z.string().min(1, "Please enter a valid invite code"),
});

export type IInviteCodeSchema = z.infer<typeof InviteCodeSchema>;

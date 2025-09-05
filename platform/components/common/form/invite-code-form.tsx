"use client";

// import { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";

import { InviteCodeSchema, IInviteCodeSchema } from "@/schema/invite-code";

import { cn } from "@/lib/utils";

import InviteCodeInput from "@/components/common/form/input/invite-code-input";
import PrimaryButton from "../buttons/primary";


export default function InviteCodeForm({ className = "" }: { className?: string }) {
    // const [isFormSubmitted, setIsFormSubmitted] = useState(false);

    const {
        register,
        handleSubmit,
        setError,
        formState: { errors },
    } = useForm<IInviteCodeSchema>({
        resolver: zodResolver(InviteCodeSchema),
    });

    // This function will be called when the form is submitted
    const onSubmit = async (data: IInviteCodeSchema) => {
        try {
            // setIsFormSubmitted(true);

            console.log("inviteCode", data.inviteCode);

        } catch (error) {
            console.error(error);
            setError("inviteCode", { message: "Something went wrong. Contact @thatsmeadarsh" });
        }
    };

    return (
        <>
            <div className="flex flex-col gap-4 items-center justify-center w-full mt-1.5">
                <form className={cn("flex flex-col gap-4 items-center justify-center select-none", className)} onSubmit={handleSubmit(onSubmit)}>
                    <InviteCodeInput register={register} />
                    <PrimaryButton type="submit" className="w-full">Unlock Access</PrimaryButton>
                </form>
                {errors.inviteCode && <p className="text-red-700 text-sm">{errors.inviteCode.message}</p>}
            </div>
        </>
    )
}



"use client";

import { useRef } from "react";

import { UseFormRegister } from "react-hook-form";
import { IInviteCodeSchema } from "@/schema/invite-code";
import { KeyCircleIcon } from "@/components/ui/key-circle";
import ShadowBox from "@/components/common/shadow-box";


export default function InviteCodeInput({ register }: { register: UseFormRegister<IInviteCodeSchema>}) {
    const inputRef = useRef<HTMLInputElement>(null);
    const { ref, ...rest } = register("inviteCode");

    const handleContainerClick = () => {
        inputRef.current?.focus();
    };

    return (
        <>
            <ShadowBox onClick={handleContainerClick} className="cursor-text">
                <KeyCircleIcon className="absolute left-6 h-6 w-6 text-[#B4B4B4]" />
                <input 
                    {...rest}
                    required
                    ref={(e) => {
                        ref(e);
                        inputRef.current = e; // my own
                    }}
                    type="text" 
                    placeholder="e.g. AVS-1234" 
                    className="placeholder:text-gray-600 h-full w-full focus:outline-none text-sm bg-transparent pl-10 z-10" 
                />
            </ShadowBox>
        </>
    )
}



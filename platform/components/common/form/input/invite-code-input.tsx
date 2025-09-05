"use client";

import { useRef } from "react";

import { UseFormRegister } from "react-hook-form";
import { IInviteCodeSchema } from "@/schema/invite-code";
import { KeyCircleIcon } from "@/components/ui/key-circle";


export default function InviteCodeInput({ register }: { register: UseFormRegister<IInviteCodeSchema>}) {
    const inputRef = useRef<HTMLInputElement>(null);
    const { ref, ...rest } = register("inviteCode");

    const handleContainerClick = () => {
        inputRef.current?.focus();
    };

    return (
        <>
            <div className="relative w-full min-h cursor-text min-w-72 md:min-w-96" onClick={handleContainerClick}>
                <div className="flex items-center gap-4 py-5 px-6 border-2 border-black rounded-xl bg-white w-full relative z-0">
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
                </div>

                {/* Back */}
                <div className="w-full h-full absolute top-1 left-1 bg-black rounded-xl -z-10"></div>
            </div>
        </>
    )
}



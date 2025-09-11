"use client";

import Image from "next/image";
import { useRef } from "react";

import { UseFormRegister } from "react-hook-form";
import { IWaitlistSchema } from "@/schema/waitlist";
import ShadowBox from "@/components/common/shadow-box";


export default function WaitlistEmailInput({ register }: { register: UseFormRegister<IWaitlistSchema>}) {
    const inputRef = useRef<HTMLInputElement>(null);
    const { ref, ...rest } = register("email");

    const handleContainerClick = () => {
        inputRef.current?.focus();
    };

    return (
        <>
            <ShadowBox onClick={handleContainerClick} className="cursor-text max-w-96">
                <Image src="/assets/icons/mail.svg" alt="Email" width={18} height={14} className="absolute left-6" />
                <input 
                    {...rest}
                    required
                    ref={(e) => {
                        ref(e);
                        inputRef.current = e; // my own
                    }}
                    type="email" 
                    placeholder="Your email address" 
                    className="placeholder:text-gray-600 h-full w-full focus:outline-none text-sm bg-transparent pl-10 z-10" 
                />
            </ShadowBox>
        </>
    )
}



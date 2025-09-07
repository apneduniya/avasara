"use client";

import { cn } from "@/lib/utils";
import { PlusIcon } from "lucide-react";
import { useState } from "react";


interface IFaqCollapsibleProps {
    question: string;
    answer: string;
    color: string;
}


export default function FaqCollapsible({ question, answer, color }: IFaqCollapsibleProps) {
    const [isOpen, setIsOpen] = useState(false);

    return (
        <>
            <div
                className={cn(
                    "flex flex-col gap-2 p-4 rounded-lg",
                    isOpen && `border border-dashed bg-[${color}]/4 my-1`
                )}
                style={{
                    borderColor: color,
                    backgroundColor: isOpen ? `${color}0A` : undefined // 0A is ~4% opacity in hex
                }}
            >
                <button
                    onClick={() => setIsOpen(!isOpen)}
                    className="flex items-center gap-2 cursor-pointer"
                    aria-expanded={isOpen}
                    aria-controls={`faq-answer-${question}`}
                >
                    <PlusIcon height={24} width={24} color={color} className={cn("transition-transform duration-300", isOpen && "rotate-45")} />
                    <h2 className="md:text-lg text-base font-medium text-left">{question}</h2>
                </button>
                <div
                    id={`faq-answer-${question}`}
                    className={cn(
                        "overflow-hidden transition-[max-height,opacity,margin-top] duration-400",
                        isOpen
                            ? "max-h-96 opacity-100 mt-2"
                            : "max-h-0 opacity-0"
                    )}
                >
                    <p className="transition-opacity duration-300 text-gray-500 text-sm md:text-base" dangerouslySetInnerHTML={{ __html: answer }}></p>
                </div>
            </div>
        </>
    )
}



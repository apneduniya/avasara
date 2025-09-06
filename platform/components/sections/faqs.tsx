"use client";

import { faqsCategoriesType, faqsData } from "@/data/faqs";
import FaqCollapsible from "@/components/common/collapsible/faq";
import { useState } from "react";


export default function FaqsSection() {
    const [activeCategory, setActiveCategory] = useState<faqsCategoriesType>("general");
    const questions = faqsData.find((category) => category.category === activeCategory)?.questions;
    const activeColor: string = faqsData.find((category) => category.category === activeCategory)?.activeColor as string;

    return (
        <>
            <section id="faqs" className="w-full h-full min-h-[50dvh] mx-auto flex xl:flex-row flex-col justify-center gap-16 md:px-40 px-8">
                <div className="xl:max-w-82 flex flex-col gap-16">
                    <h1 className="flex flex-col font-black text-4xl sm:text-5xl">Frequently asked questions</h1>
                    <div className="flex flex-wrap xl:flex-col gap-4">
                        {faqsData.map((category) => (
                            <button
                                key={category.category}
                                className="flex items-center gap-2 text-lg font-medium cursor-pointer"
                                onClick={() => setActiveCategory(category.category as faqsCategoriesType)}
                            >
                                <span
                                    style={{
                                        color: activeCategory === category.category ? category.activeColor : "var(--muted-foreground)"
                                    }}
                                >
                                    {category.label}
                                </span>
                            </button>
                        ))}
                    </div>
                </div>
                <div className="flex flex-col w-full max-w-xl">
                    {questions?.map((question) => (
                        <FaqCollapsible key={question.question} question={question.question} answer={question.answer} color={activeColor} />
                    ))}
                </div>
            </section>
        </>
    )
}



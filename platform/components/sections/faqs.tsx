"use client";

import { faqsCategoriesType, faqsData } from "@/data/faqs";
import FaqCollapsible from "@/components/common/collapsible/faq";
import { useState } from "react";
import { cn } from "@/lib/utils";

export default function FaqsSection() {
  const [activeCategory, setActiveCategory] =
    useState<faqsCategoriesType>("general");
  const questions = faqsData.find(
    (category) => category.category === activeCategory
  )?.questions;
  const activeColor: string = faqsData.find(
    (category) => category.category === activeCategory
  )?.activeColor as string;

  return (
    <>
      <section
        id="faq"
        className="w-full h-full min-h-[50dvh] max-w-[1024px] mx-auto flex flex-col lg:flex-row gap-8 lg:gap-16 px-4 sm:px-6 lg:px-0"
      >
        <div className="max-w-full lg:max-w-82 flex flex-col gap-8 lg:gap-16">
          <h1 className="flex flex-col font-black text-3xl sm:text-4xl lg:text-5xl">
            Frequently asked questions
          </h1>
          <div className="flex flex-col gap-3 lg:gap-4">
            {faqsData.map((category) => (
              <button
                key={category.category}
                className="flex items-center gap-2 text-base lg:text-lg font-medium cursor-pointer text-left"
                onClick={() =>
                  setActiveCategory(category.category as faqsCategoriesType)
                }
              >
                <span
                  style={{
                    color:
                      activeCategory === category.category
                        ? category.activeColor
                        : "var(--muted-foreground)",
                  }}
                >
                  {category.label}
                </span>
              </button>
            ))}
          </div>
        </div>
        <div className="flex flex-col w-full">
          {questions?.map((question) => (
            <FaqCollapsible
              key={question.question}
              question={question.question}
              answer={question.answer}
              color={activeColor}
            />
          ))}
        </div>
      </section>
    </>
  );
}

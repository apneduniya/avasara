import { cn } from "@/lib/utils";

export default function FeaturesCard({
  className,
  title,
  description,
  titleColor,
  descriptionColor,
  children,
}: {
  className?: string;
  title: string;
  description: string;
  titleColor?: string;
  descriptionColor?: string;
  children?: React.ReactNode;
}) {
  return (
    <>
      <div
        className={cn(
          "w-full h-full rounded-4xl border border-[#1B1B1B]/[10.2%] p-4 sm:p-6 md:p-8 lg:p-10 flex flex-col gap-3 sm:gap-4",
          className
        )}
      >
        <h1
          className={cn(
            "text-xl sm:text-2xl md:text-3xl lg:text-4xl font-black",
            `text-[${titleColor}]`
          )}
        >
          {title}
        </h1>
        <p
          className={cn(
            "text-xs sm:text-sm text-gray-500",
            `text-[${descriptionColor}]`
          )}
        >
          {description}
        </p>
        {children}
      </div>
    </>
  );
}

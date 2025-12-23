import { cn } from "@/lib/utils";
import styles from "@/styles/status.module.css";
import { Card } from "@/components/ui/card";
import basicInfo from "@/data/basic.json";
import Image from "next/image";
import { CircleCheckIcon, CircleXIcon } from "lucide-react";

interface IStatusSection {
  title: string;
  children: React.ReactNode;
  success: boolean;
}

export default function StatusSection({
  title,
  children,
  success,
}: IStatusSection) {
  return (
    <>
      <section id="status" className="w-full h-full">
        <div
          className={cn(
            "flex items-center justify-center min-h-dvh p-4",
            styles.gridBackground,
          )}
        >
          <Card className="px-4 py-8 w-full max-w-[360px] flex flex-col gap-6 items-center">
            <Image
              src={basicInfo.logo}
              alt={basicInfo.name}
              width={34}
              height={34}
              className="select-none"
            />
            <div className="flex flex-col gap-4 items-center">
              <h1 className="flex flex-row items-center gap-2 text-sm">
                {success ? (
                  <CircleCheckIcon
                    className="text-green-500"
                    height={18}
                    width={18}
                  />
                ) : (
                  <CircleXIcon
                    className="text-red-500"
                    height={18}
                    width={18}
                  />
                )}
                {title}
              </h1>
              <div className="flex flex-col gap-1 items-center text-xs text-neutral-500 text-center">
                {children}
              </div>
            </div>
          </Card>
        </div>
      </section>
    </>
  );
}

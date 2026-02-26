"use client";

import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import {
  Dialog,
  DialogContent,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import truncateString from "@/utils/truncate-string";
import { cn } from "@/lib/utils";


interface CompanyLogoProps {
  src?: string | null;
  alt?: string | null;
  companyName?: string | null;
  className?: string;
}


export function CompanyLogo({
  src,
  alt,
  companyName,
  className,
}: CompanyLogoProps) {
  const fallbackText = truncateString(companyName || "", 2);

  const avatar = (
    <Avatar
      className={cn(
        "w-14 h-14 md:w-16 md:h-16 rounded select-none",
        className,
      )}
    >
      <AvatarImage src={src || undefined} alt={alt || ""} />
      <AvatarFallback className="rounded">
        {fallbackText}
      </AvatarFallback>
    </Avatar>
  );

  // If there is no image, just render the avatar without dialog.
  if (!src) {
    return avatar;
  }

  return (
    <Dialog>
      <DialogTrigger asChild className="cursor-pointer">
        {avatar}
      </DialogTrigger>
      <DialogContent
        className="w-fit max-w-[95vw] p-0 gap-0 overflow-hidden border-none bg-transparent shadow-none"
        showCloseButton={false}
      >
        <DialogTitle className="sr-only">
          {companyName ? `${companyName} logo` : "Company logo"}
        </DialogTitle>
        <img
          src={src}
          alt={alt || companyName || ""}
          className="max-h-[90vh] w-auto object-contain rounded-md"
        />
      </DialogContent>
    </Dialog>
  );
}


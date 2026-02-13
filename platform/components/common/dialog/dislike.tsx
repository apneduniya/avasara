"use client";

import { useState } from "react";
import {
  ResponsiveDialog,
  ResponsiveDialogContent,
  ResponsiveDialogDescription,
  ResponsiveDialogHeader,
  ResponsiveDialogTitle,
} from "@/components/ui/responsive-dialog";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { cn } from "@/lib/utils";


export type DislikeReason =
  | "not_my_skillset"
  | "wrong_location"
  | "spam"
  | "irrelevant"
  | "already_knew_this"
  | "other";


interface DislikeDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onConfirm: (reason: DislikeReason, feedbackText?: string) => void;
}


const DISLIKE_REASONS: Array<{ value: DislikeReason; label: string }> = [
  { value: "irrelevant", label: "Irrelevant" },
  { value: "not_my_skillset", label: "Not my skillset" },
  { value: "wrong_location", label: "Wrong location" },
  { value: "already_knew_this", label: "I already knew this" },
  { value: "spam", label: "Spam" },
  { value: "other", label: "Other" },
];


export default function DislikeDialog({
  open,
  onOpenChange,
  onConfirm,
}: DislikeDialogProps) {
  const [selectedReason, setSelectedReason] = useState<DislikeReason | null>(
    null,
  );
  const [feedbackText, setFeedbackText] = useState("");

  const handleConfirm = () => {
    if (selectedReason) {
      onConfirm(selectedReason, feedbackText.trim() || undefined);
      // Reset state
      setSelectedReason(null);
      setFeedbackText("");
      onOpenChange(false);
    }
  };

  const handleCancel = () => {
    setSelectedReason(null);
    setFeedbackText("");
    onOpenChange(false);
  };

  return (
    <ResponsiveDialog open={open} onOpenChange={onOpenChange}>
      <ResponsiveDialogContent className="sm:max-w-md">
        <ResponsiveDialogHeader className="text-left">
          <ResponsiveDialogTitle>Help us improve</ResponsiveDialogTitle>
          <ResponsiveDialogDescription>
            Why don&apos;t you like this opportunity? Your feedback helps us show you
            better matches.
          </ResponsiveDialogDescription>
        </ResponsiveDialogHeader>

        <div className="flex flex-col gap-4 py-4 px-4 sm:px-0">
          {/* Reason buttons */}
          <div className="flex flex-col gap-2">
            {DISLIKE_REASONS.map((reason) => (
              <Button
                key={reason.value}
                variant={selectedReason === reason.value ? "default" : "outline"}
                className={cn(
                  "w-full justify-start text-left cursor-pointer",
                  selectedReason === reason.value &&
                  "bg-blue-primary text-white hover:bg-blue-primary/90",
                )}
                onClick={() => setSelectedReason(reason.value)}
              >
                {reason.label}
              </Button>
            ))}
          </div>

          {/* Optional feedback text */}
          <div className="flex flex-col gap-2">
            <label
              htmlFor="feedback-text"
              className="text-sm font-medium text-gray-700"
            >
              Additional feedback (optional)
            </label>
            <Textarea
              id="feedback-text"
              placeholder="Tell us more..."
              value={feedbackText}
              onChange={(e) => setFeedbackText(e.target.value)}
              rows={3}
              className="resize-none"
            />
          </div>

          {/* Action buttons */}
          <div className="flex flex-row gap-2 justify-end pt-2 pb-6 sm:pb-0">
            <Button variant="outline" onClick={handleCancel}>
              Cancel
            </Button>
            <Button
              onClick={handleConfirm}
              disabled={!selectedReason}
              className="bg-blue-primary text-white hover:bg-black/90 cursor-pointer"
            >
              Submit
            </Button>
          </div>
        </div>
      </ResponsiveDialogContent>
    </ResponsiveDialog>
  );
}



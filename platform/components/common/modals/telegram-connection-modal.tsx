"use client";

import { useState } from "react";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import PrimaryButton from "@/components/common/buttons/primary";
import { useAuth } from "@/hooks/use-auth";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { TELEGRAM_BOT_USERNAME } from "@/data/default";

interface TelegramConnectionModalProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
}

/**
 * Modal for connecting Telegram username to user profile
 */
export default function TelegramConnectionModal({
  open,
  onOpenChange,
}: TelegramConnectionModalProps) {
  const { user, updateProfileAsync, refetchProfile, isUpdatingProfile } =
    useAuth();
  const [telegramUsername, setTelegramUsername] = useState("");
  const [error, setError] = useState<string | null>(null);

  // Pre-fill username if user already has one
  const currentUsername =
    user?.opportunity_delivery_channel?.telegram_username || "";

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    // Validate username format
    const trimmedUsername = telegramUsername.trim();
    
    if (!trimmedUsername) {
      setError("Telegram username is required");
      return;
    }

    // Remove @ if user included it
    const cleanUsername = trimmedUsername.replace(/^@/, "");

    // Validate format: alphanumeric and underscores only, 5-32 characters
    const usernameRegex = /^[a-zA-Z0-9_]{5,32}$/;
    if (!usernameRegex.test(cleanUsername)) {
      setError(
        "Invalid username. Use 5-32 characters (letters, numbers, underscores only)",
      );
      return;
    }

    try {
      // Update profile with Telegram username
      await updateProfileAsync({
        opportunity_delivery_channel: {
          is_telegram: true,
          is_mail: user?.opportunity_delivery_channel?.is_mail || false,
          telegram_username: cleanUsername,
        },
      });

      // Refetch profile to update alert state
      await refetchProfile();

      toast.success("Telegram username connected! Now start the bot to complete setup.");
      
      // Don't close modal yet - show next step
      setTelegramUsername("");
    } catch (error) {
      console.error("Failed to update Telegram username:", error);
      setError(
        error instanceof Error
          ? error.message
          : "Failed to connect Telegram username. Please try again.",
      );
    }
  };

  const handleOpenChange = (newOpen: boolean) => {
    if (!newOpen) {
      // Reset form when closing
      setTelegramUsername("");
      setError(null);
    }
    onOpenChange(newOpen);
  };

  return (
    <Dialog open={open} onOpenChange={handleOpenChange}>
      <DialogContent className="w-full">
        <DialogHeader>
          <DialogTitle>Connect Your Telegram</DialogTitle>
          <DialogDescription>
            Enter your Telegram username to receive opportunity notifications.
            Don't include the @ symbol.
          </DialogDescription>
        </DialogHeader>
        
        <div className="bg-blue-50 dark:bg-blue-950 border border-blue-200 dark:border-blue-800 rounded-lg p-3 text-sm">
          <p className="font-medium text-blue-900 dark:text-blue-100 mb-1">
            Important: Start the bot first!
          </p>
          <p className="text-blue-800 dark:text-blue-200">
            After connecting your username, you must start the bot on Telegram to receive notifications. 
            Click the button below to open the bot.
          </p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="space-y-2">
            <label
              htmlFor="telegram-username"
              className="text-sm font-medium leading-none peer-disabled:cursor-not-allowed peer-disabled:opacity-70"
            >
              Telegram Username
            </label>
            <Input
              id="telegram-username"
              type="text"
              placeholder="username"
              value={telegramUsername}
              onChange={(e) => {
                setTelegramUsername(e.target.value);
                setError(null);
              }}
              disabled={isUpdatingProfile}
              aria-invalid={!!error}
            />
            {error && (
              <p className="text-sm text-destructive">{error}</p>
            )}
            {currentUsername && !telegramUsername && (
              <p className="text-sm text-muted-foreground">
                Current: @{currentUsername}
              </p>
            )}
          </div>

          <DialogFooter className="w-full flex flex-col gap-2">
            <Button
              type="submit"
              variant="default"
              className="w-full sm:w-auto bg-blue-primary text-white hover:bg-blue-primary/90 cursor-pointer"
              disabled={isUpdatingProfile || telegramUsername.trim() === ""}
            >
              Connect Telegram
            </Button>
            
            {currentUsername && (
              <Button
                type="button"
                variant="outline"
                className="w-full sm:w-auto"
                onClick={() => {
                  window.open(
                    `https://t.me/${TELEGRAM_BOT_USERNAME}?start=connect_telegram`,
                    "_blank"
                  );
                }}
              >
                Open Telegram Bot
              </Button>
            )}
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}


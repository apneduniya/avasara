"use client";

import { useState } from "react";
import { useAlert } from "@/hooks/use-alert";
import { Alert, AlertDescription } from "@/components/ui/alert";
import NotificationsDialog from "@/components/sections/notifications/notifications-dialog";
import { useRouter } from "next/navigation";


/**
 * Global alert component that displays the highest priority alert
 * 
 * Only one alert is shown at a time (PM trick: never show more than one).
 * Alerts are ordered by priority (impact on recommendation quality).
 */
export default function GlobalAlert() {
  const alert = useAlert();
  const router = useRouter();
  const [isNotificationsOpen, setIsNotificationsOpen] = useState(false);

  // Don't render if no alert should be shown
  if (!alert) {
    return null;
  }

  const handleAlertClick = () => {
    switch (alert.onInteract) {
      case "open-modal":
        if (alert.modalComponent === "NotificationsDialog") {
          setIsNotificationsOpen(true);
        }
        break;
      case "navigate":
        if (alert.navigateTo) {
          // For external URLs (like Telegram bot), open in new tab
          if (alert.navigateTo.startsWith("http")) {
            window.open(alert.navigateTo, "_blank");
          } else {
            // For internal routes, use router
            router.push(alert.navigateTo);
          }
        }
        break;
      case "none":
        // No action on click
        break;
    }
  };

  // Determine if alert is clickable
  const isClickable =
    alert.onInteract === "open-modal" || alert.onInteract === "navigate";

  return (
    <>
      <Alert
        variant={alert.variant}
        dismissible={alert.dismissible}
        showIcon={false}
        className={`sticky top-0 z-40 rounded-none border-x-0 ${
          isClickable ? "cursor-pointer hover:opacity-90 transition-opacity" : ""
        }`}
        onClick={isClickable ? handleAlertClick : undefined}
        role={isClickable ? "button" : "alert"}
        tabIndex={isClickable ? 0 : undefined}
        onKeyDown={
          isClickable
            ? (e) => {
                if (e.key === "Enter" || e.key === " ") {
                  e.preventDefault();
                  handleAlertClick();
                }
              }
            : undefined
        }
      >
        <AlertDescription
          className={`text-sm font-medium ${
            alert.variant === "warning"
              ? "text-yellow-800 dark:text-yellow-300"
              : ""
          }`}
        >
          {alert.message}
        </AlertDescription>
      </Alert>

      {/* Render appropriate modal based on alert configuration */}
      {alert.modalComponent === "NotificationsDialog" && (
        <NotificationsDialog
          open={isNotificationsOpen}
          onOpenChange={setIsNotificationsOpen}
        />
      )}
    </>
  );
}


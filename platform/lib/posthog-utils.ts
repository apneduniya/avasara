import posthog from "posthog-js";

/**
 * Check if PostHog is initialized and ready to use
 */
export function isPostHogReady(): boolean {
  if (typeof window === "undefined") return false;
  return posthog && posthog.__loaded === true;
}

/**
 * Safely capture a PostHog event
 * Only captures if PostHog is initialized
 */
export function safeCapture(
  eventName: string,
  properties?: Record<string, any>,
): void {
  if (isPostHogReady()) {
    posthog.capture(eventName, properties);
  } else if (process.env.NODE_ENV === "development") {
    console.debug(`[PostHog] Event not captured (not initialized): ${eventName}`, properties);
  }
}

/**
 * Safely identify a user in PostHog
 */
export function safeIdentify(
  distinctId: string,
  properties?: Record<string, any>,
): void {
  if (isPostHogReady()) {
    posthog.identify(distinctId, properties);
  } else if (process.env.NODE_ENV === "development") {
    console.debug(`[PostHog] Identify not called (not initialized): ${distinctId}`, properties);
  }
}

/**
 * Safely reset PostHog session
 */
export function safeReset(): void {
  if (isPostHogReady()) {
    posthog.reset();
  }
}

/**
 * Safely capture an exception in PostHog
 */
export function safeCaptureException(error: Error | unknown): void {
  if (isPostHogReady()) {
    posthog.captureException(error);
  } else if (process.env.NODE_ENV === "development") {
    console.debug("[PostHog] Exception not captured (not initialized):", error);
  }
}


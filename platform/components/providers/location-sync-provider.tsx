"use client";

import { useLocationSync } from "@/hooks/use-location-sync";

/**
 * Component that handles background location synchronization.
 * It doesn't render anything.
 */
export default function LocationSyncProvider() {
  useLocationSync();
  return null;
}

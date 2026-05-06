"use client";

import {
    ResponsiveDialog,
    ResponsiveDialogContent,
    ResponsiveDialogDescription,
    ResponsiveDialogHeader,
    ResponsiveDialogTitle,
} from "@/components/ui/responsive-dialog";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Switch } from "@/components/ui/switch";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useState, useEffect } from "react";
import platformLogoData from "@/data/platform-logo.json";
import Image from "next/image";
import { cn } from "@/lib/utils";
import { useNotificationPreferences } from "@/hooks/use-notifications";
import { ChannelStatus, NotificationFrequency } from "@/types/notifications";
import { toast } from "sonner";
import { BellRing, Loader2 } from "lucide-react";
import { authClient } from "@/lib/auth-client";


const NOTIFICATION_FREQUENCIES = [
    {
        value: "realtime",
        label: "Realtime",
    },
    {
        value: "daily",
        label: "Daily Summary",
    },
];

const NOTIFICATION_CHANNELS = [
    {
        value: "whatsapp",
        label: "WhatsApp",
        icon: platformLogoData.whatsapp.logo,
    },
    {
        value: "telegram",
        label: "Telegram",
        icon: platformLogoData.telegram.logo,
    },
    {
        value: "poke",
        label: "Poke",
        icon: platformLogoData.poke.logo,
    },
] as const;


export default function NotificationsDialog({
    open,
    onOpenChange
}: {
    open: boolean;
    onOpenChange: (open: boolean) => void
}) {
    const { preferences, channelsStatus, isLoading, updatePreferences, connectPoke, disconnectPoke, isPokeConnecting, isPokeDisconnecting } = useNotificationPreferences();

    // Local state for optimistic updates and UI handling
    const [frequency, setFrequency] = useState<string>("realtime");
    const [emailEnabled, setEmailEnabled] = useState(true);
    const [activeChannel, setActiveChannel] = useState<string | null>(null);
    const [isTelegramConnecting, setIsTelegramConnecting] = useState(false);
    const [pokeApiKey, setPokeApiKey] = useState("");

    // Sync local state when preferences load
    useEffect(() => {
        if (preferences) {
            setFrequency(preferences.notification_frequency);
            setEmailEnabled(preferences.opportunity_delivery_channel?.is_email ?? true);
            setActiveChannel(preferences.opportunity_delivery_channel?.preferred_channel || null);
        }
    }, [preferences]);

    useEffect(() => {
        if (isTelegramConnecting && open) {
            // Give a small timeout to ensure the container is mounted
            const timer = setTimeout(() => {
                authClient.initTelegramWidget(
                    "telegram-login-container",
                    {
                        size: "medium",
                        showUserPhoto: false,
                        cornerRadius: 8,
                    },
                    async (authData) => {
                        try {
                            const result = await authClient.linkTelegram(authData as any);
                            if (result.error) {
                                toast.error(result.error.message || "Failed to link Telegram");
                            } else {
                                // Sync with user_profile in our API
                                await updatePreferences({
                                    notification_frequency: preferences?.notification_frequency || "realtime",
                                    opportunity_delivery_channel: {
                                        ...(preferences?.opportunity_delivery_channel || {}),
                                        telegram_username: authData.username,
                                        telegram_chat_id: authData.id,
                                        is_telegram: true,
                                        preferred_channel: "telegram"
                                    }
                                });
                                toast.success("Telegram connected successfully");
                                setIsTelegramConnecting(false);
                            }
                        } catch (err) {
                            console.error("Telegram connection error:", err);
                            toast.error("An error occurred during Telegram connection");
                        }
                    }
                );
            }, 100);
            return () => clearTimeout(timer);
        }
    }, [isTelegramConnecting, open, preferences, updatePreferences]);

    const handleUpdatePreferences = async (updates: {
        frequency?: string;
        emailEnabled?: boolean;
        activeChannel?: string | null;
    }) => {
        if (!preferences) return;

        try {
            const newActive = updates.activeChannel !== undefined ? updates.activeChannel : activeChannel;

            await updatePreferences({
                notification_frequency: (updates.frequency || frequency) as NotificationFrequency,
                opportunity_delivery_channel: {
                    ...(preferences.opportunity_delivery_channel || {}),
                    is_email: updates.emailEnabled !== undefined ? updates.emailEnabled : emailEnabled,
                    preferred_channel: newActive as "telegram" | "whatsapp" | "poke" | null,
                    is_telegram: newActive === "telegram",
                    is_whatsapp: newActive === "whatsapp",
                    is_poke: newActive === "poke",
                }
            });
            toast.success("Preferences updated");
        } catch (error) {
            toast.error("Failed to update preferences");
        }
    };

    const handleFrequencyChange = (value: string) => {
        setFrequency(value);
        handleUpdatePreferences({ frequency: value });
    };

    const handleEmailToggle = (enabled: boolean) => {
        setEmailEnabled(enabled);
        handleUpdatePreferences({ emailEnabled: enabled });
    };

    const handleConnect = async (channelValue: (typeof NOTIFICATION_CHANNELS)[number]["value"]) => {
        if (channelValue === "telegram") {
            setIsTelegramConnecting(true);
        } else if (channelValue === "whatsapp") {
            toast.info("WhatsApp connection coming soon!");
        } else if (channelValue === "poke") {
            if (!pokeApiKey.trim()) {
                toast.error("Paste your Poke V2 API key first");
                return;
            }
            const response = await connectPoke(pokeApiKey.trim());
            if (response.success) {
                setPokeApiKey("");
                setActiveChannel("poke");
                toast.success("Poke connected");
            } else {
                toast.error(response.error || "Failed to connect Poke");
            }
        }
    };

    const handleDisconnect = async (channelValue: string) => {
        if (channelValue === "poke") {
            const response = await disconnectPoke();
            if (response.success) {
                setActiveChannel(activeChannel === "poke" ? null : activeChannel);
                toast.success("Poke disconnected");
            } else {
                toast.error(response.error || "Failed to disconnect Poke");
            }
        } else if (channelValue === "telegram") {
            try {
                // Unlink from Better Auth
                const result = await authClient.unlinkTelegram();
                if (result.error) {
                    toast.error(result.error.message || "Failed to unlink Telegram");
                    return;
                }

                // Clear from user profile in API
                await updatePreferences({
                    notification_frequency: preferences?.notification_frequency || "realtime",
                    opportunity_delivery_channel: {
                        ...(preferences?.opportunity_delivery_channel || {}),
                        telegram_username: null,
                        telegram_chat_id: null,
                        is_telegram: false,
                        preferred_channel: activeChannel === "telegram" ? null : (activeChannel as any)
                    }
                });

                setActiveChannel(activeChannel === "telegram" ? null : activeChannel);
                toast.success("Telegram disconnected");
            } catch (error) {
                console.error("Telegram disconnect error:", error);
                toast.error("Failed to disconnect Telegram");
            }
        } else {
            const newActiveChannel = activeChannel === channelValue ? null : activeChannel;
            setActiveChannel(newActiveChannel);
            handleUpdatePreferences({ activeChannel: newActiveChannel });
        }
    };

    const handleSetActive = (channelValue: string) => {
        const status = channelsStatus?.[channelValue as keyof typeof channelsStatus];
        if (status === "not_connected" || status === "error") {
            toast.error(`Please connect ${channelValue} first`);
            return;
        }
        setActiveChannel(channelValue);
        handleUpdatePreferences({ activeChannel: channelValue });
    };

    return (
        <ResponsiveDialog open={open} onOpenChange={onOpenChange}>
            <ResponsiveDialogContent>
                <ResponsiveDialogHeader className="px-4 sm:px-0 text-left">
                    <ResponsiveDialogTitle className="text-black">Notifications Preferences</ResponsiveDialogTitle>
                    <ResponsiveDialogDescription className="text-slate-500 text-left">
                        Control how often notifications are sent and where they are delivered.
                    </ResponsiveDialogDescription>
                </ResponsiveDialogHeader>

                {isLoading ? (
                    <div className="flex items-center justify-center py-8">
                        <Loader2 className="w-6 h-6 animate-spin text-blue-primary" />
                    </div>
                ) : (
                    <div className="flex flex-col gap-4 py-2 px-4 sm:px-0">
                        <div className="flex flex-col gap-3">
                            <Label className="text-base font-semibold text-black">Update Frequency</Label>
                            <Select value={frequency} onValueChange={handleFrequencyChange}>
                                <SelectTrigger className="w-full border-slate-200 cursor-pointer">
                                    <SelectValue placeholder="Select frequency" />
                                </SelectTrigger>
                                <SelectContent>
                                    {NOTIFICATION_FREQUENCIES.map((freq) => (
                                        <SelectItem key={freq.value} value={freq.value}>{freq.label}</SelectItem>
                                    ))}
                                </SelectContent>
                            </Select>
                            <p className="text-xs text-slate-500">Applies to the active delivery channel.</p>
                        </div>

                        <div className="h-[1px] bg-slate-100" />

                        <div className="flex flex-col gap-4">
                            <div>
                                <Label className="text-base font-semibold text-black">Delivery Channels</Label>
                                <span className="text-xs text-slate-500 block">
                                    Select the delivery channel you want to use to receive notifications.
                                </span>
                            </div>

                            {NOTIFICATION_CHANNELS.map((channel) => {
                                const status = channelsStatus?.[channel.value as keyof typeof channelsStatus] || "not_connected";
                                const isPoke = channel.value === "poke";

                                return (
                                    <div key={channel.value} className="flex flex-col gap-2">
                                        <DeliveryChannels
                                            channel={channel}
                                            status={status}
                                            onConnect={() => handleConnect(channel.value)}
                                            onDisconnect={() => handleDisconnect(channel.value)}
                                            onSetActive={() => handleSetActive(channel.value)}
                                            isConnecting={(channel.value === "telegram" && isTelegramConnecting) || (isPoke && isPokeConnecting)}
                                            isDisconnecting={isPoke && isPokeDisconnecting}
                                        />
                                        {isPoke && (
                                            <div className="ml-11 flex flex-col gap-2">
                                                <span className="text-xs text-slate-500">
                                                    Create a API key in{" "}
                                                    <a
                                                        href="https://poke.com/kitchen/api-keys"
                                                        target="_blank"
                                                        rel="noreferrer"
                                                        className="font-medium text-blue-primary hover:underline"
                                                    >
                                                        Poke Kitchen
                                                    </a>
                                                    , then paste it here.
                                                </span>
                                                {(status === "not_connected" || status === "error") ? (
                                                    <Input
                                                        type="password"
                                                        value={pokeApiKey}
                                                        onChange={(event) => setPokeApiKey(event.target.value)}
                                                        placeholder="Poke V2 API key"
                                                        className="h-9 border-slate-200 text-sm"
                                                    />
                                                ) : preferences?.opportunity_delivery_channel?.poke_key_hint ? (
                                                    <span className="text-xs text-slate-500">
                                                        Connected key: {preferences.opportunity_delivery_channel.poke_key_hint}
                                                    </span>
                                                ) : null}
                                                {status === "error" && (
                                                    <span className="text-xs text-red-600">
                                                        Poke needs a new API key before it can receive alerts.
                                                    </span>
                                                )}
                                            </div>
                                        )}
                                    </div>
                                );
                            })}
                        </div>

                        <div className="h-[1px] bg-slate-100" />

                        <div className="flex items-center justify-between space-x-4 pb-6 sm:pb-0">
                            <div className="flex flex-col space-y-1">
                                <Label htmlFor="email-notifs" className="text-base font-semibold text-black">Email</Label>
                                <span className="text-xs text-slate-500">
                                    Receive weekly digest and important emails
                                </span>
                            </div>
                            <Switch
                                id="email-notifs"
                                className="cursor-pointer data-[state=checked]:bg-blue-primary"
                                checked={emailEnabled}
                                onCheckedChange={handleEmailToggle}
                            />
                        </div>
                    </div>
                )}
            </ResponsiveDialogContent>
        </ResponsiveDialog>
    );
}




function DeliveryChannels({
    channel,
    status,
    onConnect,
    onDisconnect,
    onSetActive,
    isConnecting,
    isDisconnecting
}: {
    channel: typeof NOTIFICATION_CHANNELS[number],
    status: ChannelStatus,
    onConnect: () => void,
    onDisconnect: () => void,
    onSetActive: () => void,
    isConnecting?: boolean,
    isDisconnecting?: boolean
}) {
    const isConnected = status === "active" || status === "connected";
    const isActive = status === "active";
    const hasError = status === "error";

    return (
        <div className="flex items-center justify-between group min-h-[40px]">
            <div className="flex items-center gap-3">
                <div className="relative">
                    {channel.icon ? (
                        <Image
                            src={channel.icon}
                            alt={channel.label}
                            width={32}
                            height={32}
                            className={cn(
                                "w-8 h-8 object-cover rounded-full transition-opacity",
                                !isConnected && "opacity-50 grayscale"
                            )}
                        />
                    ) : (
                        <div className={cn(
                            "w-8 h-8 rounded-full border border-slate-200 flex items-center justify-center transition-opacity",
                            isConnected ? "text-blue-primary bg-blue-50" : "text-slate-400 bg-slate-50"
                        )}>
                            <BellRing className="w-4 h-4" />
                        </div>
                    )}
                    {isActive && (
                        <div className="absolute -top-1 -right-1 w-3 h-3 bg-green-500 border-2 border-white rounded-full" />
                    )}
                </div>
                <div className="flex flex-col">
                    <span className={cn("font-medium", isConnected ? "text-black" : hasError ? "text-red-700" : "text-slate-400")}>
                        {channel.label}
                    </span>
                </div>
            </div>

            <div className="flex items-center gap-2">
                {isConnecting ? (
                    <div id="telegram-login-container" className="h-8"></div>
                ) : status === "not_connected" || hasError ? (
                    <Button
                        variant="default"
                        size="sm"
                        onClick={onConnect}
                        className="bg-blue-primary hover:bg-blue-primary/90 cursor-pointer h-8 text-xs px-4"
                    >
                        {hasError ? "Reconnect" : "Connect"}
                    </Button>
                ) : (
                    <>
                        {status === "connected" ? (
                            <Button
                                variant="outline"
                                size="sm"
                                onClick={onSetActive}
                                className="border-slate-200 text-slate-600 hover:bg-slate-50 cursor-pointer h-8 text-xs px-3"
                            >
                                Set Active
                            </Button>
                        ) : (
                            <div className="bg-green-50 text-green-700 text-xs px-3 py-1 rounded-md font-medium border border-green-100 h-8 flex items-center">
                                Active
                            </div>
                        )}
                        <Button
                            variant="ghost"
                            size="sm"
                            onClick={onDisconnect}
                            disabled={isDisconnecting}
                            className="text-slate-400 hover:text-red-600 hover:bg-red-50 cursor-pointer h-8 px-2"
                            title="Disconnect"
                        >
                            <span className="text-xs">Disconnect</span>
                        </Button>
                    </>
                )}
            </div>
        </div>
    );
}

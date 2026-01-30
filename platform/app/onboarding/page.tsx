"use client";

import { Suspense } from "react";
import Loading from "@/components/common/loading";
import StatusSection from "@/components/sections/status";
import {
  AVAILABLE_DELIVERY_CHANNELS,
  AVAILABLE_KEY_SKILLS,
  PROFESSIONAL_STATUS,
} from "@/data/default";
import { useAuth } from "@/hooks/use-auth";
import { IOnboardingSchema, OnboardingSchema } from "@/schema/onboarding";
import { zodResolver } from "@hookform/resolvers/zod";
import Image from "next/image";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useForm } from "react-hook-form";
import { useState, useEffect } from "react";
import useMediaQuery from "@/hooks/use-media-query";
import TruckAnimationButton from "@/components/common/buttons/truck-animation";
import Confetti from "@/components/common/confetti";
import { OnboardingService } from "@/services/onboarding";
import { InviteCodeService } from "@/services/invite-code";
import { useQueryClient } from "@tanstack/react-query";
import { authKeys } from "@/hooks/use-auth";
import type { ProfessionalStatus, DeliveryChannel } from "@/types/default";
import { toast } from "sonner";
import posthog from "posthog-js";


const ONBOARDING_STORAGE_KEY = "onboarding_data";

function OnboardingPageContent() {
  const { isAuthenticated, isLoading, isOnboardingCompleted, user, userId } =
    useAuth();
  const router = useRouter();
  const queryClient = useQueryClient();
  const searchParams = useSearchParams();
  const step = parseInt(searchParams.get("step") ?? "1") as 1 | 2 | 3;
  const isSmallLaptop = useMediaQuery("(max-width: 1280px)");

  const [isSuccess, setIsSuccess] = useState(false);
  const [startAnimation, setStartAnimation] = useState(false);
  const [isFormSubmitted, setIsFormSubmitted] = useState(false);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [city, setCity] = useState<string | null>(null);
  const [country, setCountry] = useState<string | null>(null);

  const onboardingService = new OnboardingService();
  const inviteCodeService = new InviteCodeService();

  // Load from sessionStorage on mount
  const getStoredData = (): Partial<IOnboardingSchema> => {
    if (typeof window === "undefined") return {};
    try {
      const stored = sessionStorage.getItem(ONBOARDING_STORAGE_KEY);
      return stored ? JSON.parse(stored) : {};
    } catch {
      return {};
    }
  };

  const storedData = getStoredData();

  const {
    handleSubmit,
    formState: { errors },
    setValue,
    watch,
  } = useForm<IOnboardingSchema>({
    resolver: zodResolver(OnboardingSchema),
    mode: "onSubmit", // Only validate on submit, not on change
    defaultValues: {
      role:
        (storedData.role as IOnboardingSchema["role"]) ||
        ("" as IOnboardingSchema["role"]),
      keySkills: storedData.keySkills || [],
      deliveryChannel: storedData.deliveryChannel || undefined,
    },
  });

  const formData = watch();

  // Save to sessionStorage whenever form data changes
  useEffect(() => {
    if (typeof window === "undefined") return;
    try {
      sessionStorage.setItem(ONBOARDING_STORAGE_KEY, JSON.stringify(formData));
    } catch (error) {
      console.error("Failed to save onboarding data to sessionStorage:", error);
    }
  }, [formData]);

  // Redirect if already onboarded
  // useEffect(() => {
  //     if (isAuthenticated && isOnboardingCompleted) {
  //         router.replace("/dashboard");
  //     }
  // }, [isAuthenticated, isOnboardingCompleted, router]);

  // Redirect if not authenticated
  useEffect(() => {
    if (!isLoading && !isAuthenticated) {
      router.replace("/");
    }
  }, [isLoading, isAuthenticated, router]);

  // Fetch location on mount
  useEffect(() => {
    const fetchLocation = async () => {
      try {
        const response = await fetch("/api/get-location");
        const data = await response.json();
        if (data.success) {
          setCity(data.city);
          setCountry(data.country);
        }
      } catch (error) {
        console.error("Failed to fetch location:", error);
        // Silently fail - location is optional
      }
    };

    if (isAuthenticated) {
      fetchLocation();
    }
  }, [isAuthenticated]);

  /**
   * Navigate to the next step of the onboarding process
   */
  const next = () => {
    const params = new URLSearchParams(searchParams.toString());
    params.set("step", String(step + 1));

    router.push(`?${params.toString()}`);
  };

  if (isLoading)
    return <Loading description="Preparing your onboarding process" />;

  // User is authenticated and onboarded
  // if (isAuthenticated && isOnboardingCompleted) {
  //     return <StatusSection title="Onboarding Completed" success={true}>
  //         <p>Looks like you've already completed your onboarding</p>
  //         <p>Redirecting you to the dashboard. Or you can click <Link href="/dashboard" className="text-blue-primary">here</Link>.</p>
  //     </StatusSection>
  // }

  // User is not authenticated
  if (!isAuthenticated) {
    return (
      <StatusSection title="Unauthorized" success={false}>
        <p>Login first to start your onboarding</p>
        <p>
          Redirecting you to the home page. Or you can click{" "}
          <Link href="/" className="text-blue-primary">
            here
          </Link>
          .
        </p>
      </StatusSection>
    );
  }

  const content = {
    1: {
      heading: "What describes you best?",
      subHeading:
        "Just 3 quick questions to personalize your opportunity feed.",
    },
    2: {
      heading: "What are your top skills?",
      subHeading: "Select up to 3 skills that you are most interested in.",
    },
    3: {
      heading: "Where do you want to get notified?",
      subHeading: "We'll send you 2-5 opportunities per day, only if they match your profile.",
    },
  };

  // This function will be called when the truck animation is complete
  const handleTimeOut = () => {
    setIsSuccess(true);
    toast.success("Redirecting you to the dashboard...");

    // Track onboarding completed event and identify user
    if (userId && user) {
      posthog.identify(userId, {
        email: user.email,
        name: user.name || user.full_name,
      });
      posthog.capture("onboarding_completed", {
        user_id: userId,
        email: user.email,
      });
    }

    // Navigate to dashboard after animation completes
    setTimeout(() => {
      router.push("/dashboard");
    }, 1000); // Wait 1 second for confetti to show
  };

  const mapRoleToBackend = (
    role: ProfessionalStatus,
  ):
    | "student"
    | "employed"
    | "freelancer"
    | "intern"
    | "indie hacker"
    | "other" => {
    switch (role) {
      case "student":
        return "student";
      case "employed":
        return "employed";
      case "freelancer":
        return "freelancer";
      case "intern":
        return "intern";
      case "indie_hacker":
        return "indie hacker"; // Backend expects space, not underscore
      default:
        return "other";
    }
  };

  const onSubmit = async (data: IOnboardingSchema) => {
    if (!user || !userId) {
      setSubmitError("User not authenticated");
      return;
    }

    setIsFormSubmitted(true);
    setSubmitError(null);

    toast.promise(
      async () => {
        // Get invite code info from localStorage
        const storedInviteCode =
          typeof window !== "undefined"
            ? localStorage.getItem("invite_code")
            : null;
        const invitedByUserId =
          typeof window !== "undefined"
            ? localStorage.getItem("inviter_user_id")
            : null;

        const response = await onboardingService.submitOnboarding({
          full_name: user.full_name || user.name || "",
          email: user.email || "",
          professional_status: mapRoleToBackend(data.role),
          key_skills: data.keySkills.map((s) => s),
          delivery_channel: {
            preferred_channel: data.deliveryChannel,
            is_telegram: data.deliveryChannel === "telegram",
            telegram_username: "",
            is_whatsapp: data.deliveryChannel === "whatsapp",
            whatsapp_phone_number: null,
            whatsapp_verified: false,
          },
          invited_by_user_id: invitedByUserId || undefined,
          city: city || undefined,
          country: country || undefined,
        });

        if (!response.success) {
          setIsFormSubmitted(false);
          throw new Error(response.error || "Onboarding failed");
        }

        // Redeem invite code if one was used (only after successful onboarding)
        if (storedInviteCode && user.email) {
          try {
            await inviteCodeService.redeemInviteCode(
              storedInviteCode,
              user.email,
            );
            console.log("Invite code redeemed successfully after onboarding");
          } catch (error) {
            // Log but don't fail onboarding if redemption fails
            console.error(
              "Failed to redeem invite code after onboarding:",
              error,
            );
          }
          // Clean up stored invite code
          if (typeof window !== "undefined") {
            localStorage.removeItem("invite_code");
            localStorage.removeItem("inviter_user_id");
          }
        }

        // Invalidate the cached profile so it refetches with fresh data
        await queryClient.invalidateQueries({
          queryKey: authKeys.profile(userId),
        });

        // Clear sessionStorage after successful submission
        if (typeof window !== "undefined") {
          sessionStorage.removeItem(ONBOARDING_STORAGE_KEY);
        }

        // Track GA4 onboarding_complete event (business conversion)
        // Import dynamically to avoid SSR issues
        if (typeof window !== "undefined") {
          const { trackGA4Event } = await import("@/lib/analytics");
          trackGA4Event("onboarding_complete", {
            skills_count: data.keySkills.length,
            professional_status: data.role,
            delivery_channel: data.deliveryChannel,
          });
        }

        return { userName: user.name || user.full_name || "User" };
      },
      {
        loading: "Setting up your profile...",
        success: (data) => {
          setStartAnimation(true);
          return `Welcome aboard, ${data.userName}!`;
        },
        error: (err) => {
          setIsFormSubmitted(false);
          return err.message || "Something went wrong. Please try again.";
        },
      },
    );
  };

  return (
    <>
      <main className="h-full w-full bg-[#F2F2F2] min-h-dvh relative flex items-center justify-center sm:overflow-hidden">
        <form
          className="flex flex-col gap-7 items-center justify-center mt-24 sm:mt-0 px-7 py-7 sm:p-0"
          onSubmit={handleSubmit(onSubmit)}
        >
          <div className="flex flex-col gap-3 items-center">
            <p className="font-light text-center text-sm sm:text-base">
              {content[step].subHeading}
            </p>
            <h1 className="font-medium text-center text-2xl sm:text-4xl">
              {content[step].heading}
            </h1>
          </div>
          {step === 1 && (
            <ProfessionalStatus
              onChange={(value) => setValue("role", value)}
              next={next}
            />
          )}
          {step === 2 && (
            <KeySkills
              onChange={(value) => setValue("keySkills", value)}
              next={next}
            />
          )}
          {step === 3 && (
            <DeliveryChannels
              onChange={(value) => setValue("deliveryChannel", value)}
            />
          )}
          {submitError && (
            <div className="bg-red-50 border border-red-200 rounded-lg p-4 max-w-md">
              <p className="text-red-700 text-sm">{submitError}</p>
            </div>
          )}
          {Object.keys(errors).length > 0 && (
            <div className="bg-red-50 border border-red-200 rounded-lg p-4 max-w-md">
              <p className="text-red-700 text-sm font-medium mb-2">
                Please fix the following:
              </p>
              {errors.role && (
                <p className="text-red-600 text-sm">• {errors.role.message}</p>
              )}
              {errors.keySkills && (
                <p className="text-red-600 text-sm">
                  • {errors.keySkills.message}
                </p>
              )}
              {errors.deliveryChannel && (
                <p className="text-red-600 text-sm">
                  • {errors.deliveryChannel.message}
                </p>
              )}
            </div>
          )}
          {step === 3 && (
            <TruckAnimationButton
              type="submit"
              handleTimeOut={handleTimeOut}
              startAnimation={startAnimation}
              disabled={isFormSubmitted}
              text="Let's go!"
              successText="Welcome to the family!"
            />
          )}
        </form>

        {/* Logo */}
        <Image
          src="/assets/ava/logo.svg"
          alt="Logo"
          width={44.43}
          height={41.94}
          className="absolute top-8 xl:top-16 left-8 xl:left-16 select-none"
        />

        {/* Opportunity Posts */}
        {!isSmallLaptop && (
          <>
            <Image
              src="/assets/images/opportunity-posts/post-2.webp"
              alt="Opportunity Post 2"
              width={360}
              height={453}
              className="object-cover absolute top-1/2 -translate-y-1/2 -left-44 select-none"
            />
            <Image
              src="/assets/images/opportunity-posts/post-5.webp"
              alt="Opportunity Post 5"
              width={324.96}
              height={177}
              className="object-cover absolute -bottom-8 -left-20 select-none"
            />
            <Image
              src="/assets/images/opportunity-posts/post-4.webp"
              alt="Opportunity Post 4"
              width={380}
              height={247.51}
              className="object-cover absolute -top-28 -right-24 select-none"
            />
            <Image
              src="/assets/images/opportunity-posts/post-3.webp"
              alt="Opportunity Post 3"
              width={380}
              height={254}
              className="object-cover absolute top-1/2 -translate-y-1/2 -right-48 select-none"
            />
            <Image
              src="/assets/images/opportunity-posts/post-1.webp"
              alt="Opportunity Post 1"
              width={380}
              height={336}
              className="object-cover absolute -bottom-16 -right-36 select-none"
            />
          </>
        )}
        {isSuccess && <Confetti />}
      </main>
    </>
  );
}

interface ProfessionalStatusProps {
  onChange: (value: IOnboardingSchema["role"]) => void;
  next: () => void;
}

function ProfessionalStatus({ onChange, next }: ProfessionalStatusProps) {
  // Load from sessionStorage on mount
  const getStoredRole = (): IOnboardingSchema["role"] => {
    if (typeof window === "undefined") return "" as IOnboardingSchema["role"];
    try {
      const stored = sessionStorage.getItem(ONBOARDING_STORAGE_KEY);
      if (stored) {
        const data = JSON.parse(stored);
        return (
          (data.role as IOnboardingSchema["role"]) ||
          ("" as IOnboardingSchema["role"])
        );
      }
    } catch {}
    return "" as IOnboardingSchema["role"];
  };

  const [selectedStatus, setSelectedStatus] =
    useState<IOnboardingSchema["role"]>(getStoredRole());

  const handleChange = (value: IOnboardingSchema["role"]) => {
    onChange(value);
    setSelectedStatus(value);

    // Track professional status selection
    posthog.capture("professional_status_selected", {
      professional_status: value,
    });
    posthog.capture("onboarding_step_completed", {
      step: 1,
      step_name: "professional_status",
      selected_value: value,
    });

    next();
  };

  return (
    <>
      <div className="w-full grid grid-cols-1 xs:grid-cols-2 sm:grid-cols-3 gap-6">
        {PROFESSIONAL_STATUS.map((status) => (
          <button
            type="button"
            onClick={() => handleChange(status.label)}
            key={status.label}
            className="w-full flex items-center justify-center gap-3 px-8 py-2.5 rounded-3xl cursor-pointer border"
            style={{
              borderColor:
                selectedStatus === status.label
                  ? "rgba(27, 27, 27, 0.102)"
                  : status.color,
              backgroundColor:
                selectedStatus === status.label
                  ? status.bgColor
                  : "transparent",
            }}
          >
            {status.icon && (
              <Image
                src={status.icon}
                alt={status.label}
                width={24}
                height={24}
                className="select-none"
              />
            )}
            <span className="capitalize" style={{ color: status.color }}>
              {status.title}
            </span>
          </button>
        ))}
      </div>
    </>
  );
}

interface KeySkillsProps {
  onChange: (value: IOnboardingSchema["keySkills"]) => void;
  next: () => void;
}

function KeySkills({ onChange, next }: KeySkillsProps) {
  // Load from sessionStorage on mount
  const getStoredSkills = (): IOnboardingSchema["keySkills"] => {
    if (typeof window === "undefined") return [];
    try {
      const stored = sessionStorage.getItem(ONBOARDING_STORAGE_KEY);
      if (stored) {
        const data = JSON.parse(stored);
        return data.keySkills || [];
      }
    } catch {}
    return [];
  };

  const [selectedSkills, setSelectedSkills] =
    useState<IOnboardingSchema["keySkills"]>(getStoredSkills());

  // Sync with sessionStorage on mount
  useEffect(() => {
    const stored = getStoredSkills();
    if (stored.length > 0) {
      setSelectedSkills(stored);
      onChange(stored);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleChange = (skill: IOnboardingSchema["keySkills"][number]) => {
    // If already selected, allow deselect
    let newSkills;

    if (selectedSkills.includes(skill)) {
      newSkills = selectedSkills.filter((s) => s !== skill);
    } else {
      // Prevent selecting more than 3 skills
      if (selectedSkills.length >= 3) {
        return;
      }
      newSkills = [...selectedSkills, skill];
    }

    setSelectedSkills(newSkills);
    onChange(newSkills);

    // Track skill selection
    posthog.capture("skill_selected", {
      skill: skill,
      total_selected: newSkills.length,
    });

    // If exactly 3 selected after this change, proceed to next
    if (newSkills.length === 3) {
      posthog.capture("onboarding_step_completed", {
        step: 2,
        step_name: "key_skills",
        selected_skills: newSkills,
      });
      next();
    }
  };

  return (
    <>
      <div className="w-full grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6">
        {AVAILABLE_KEY_SKILLS.map((skill) => (
          <button
            type="button"
            onClick={() => handleChange(skill.label)}
            key={skill.label}
            className="flex items-center justify-center gap-3 px-8 py-2.5 rounded-3xl cursor-pointer border bg-white"
            style={{
              borderColor: selectedSkills.includes(skill.label)
                ? "rgba(27, 27, 27, 0.102)"
                : "#1B1B1B",
              backgroundColor: selectedSkills.includes(skill.label)
                ? "#C6D8FF"
                : "transparent",
            }}
          >
            <span
              className="capitalize"
              style={{
                color: selectedSkills.includes(skill.label)
                  ? "#0C1937"
                  : "black",
              }}
            >
              {skill.title}
            </span>
          </button>
        ))}
      </div>
    </>
  );
}

interface DeliveryChannelsProps {
  onChange: (value: IOnboardingSchema["deliveryChannel"]) => void;
}

function DeliveryChannels({ onChange }: DeliveryChannelsProps) {
  // Load from sessionStorage on mount
  const getStoredChannel = (): string | null => {
    if (typeof window === "undefined") return null;
    try {
      const stored = sessionStorage.getItem(ONBOARDING_STORAGE_KEY);
      if (stored) {
        const data = JSON.parse(stored);
        const schemaValue = data.deliveryChannel;
        // Convert schema value back to display value
        return schemaValue === "telegram" ? "Telegram" : schemaValue === "whatsapp" ? "WhatsApp" : null;
      }
    } catch {}
    return null;
  };

  const [selectedChannel, setSelectedChannel] =
    useState<string | null>(getStoredChannel());

  // Sync with sessionStorage on mount
  useEffect(() => {
    const stored = getStoredChannel();
    if (stored) {
      setSelectedChannel(stored);
      // Convert display value to schema value for onChange
      const schemaValue = stored === "Telegram" ? "telegram" : "whatsapp";
      onChange(schemaValue as IOnboardingSchema["deliveryChannel"]);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleChange = (displayName: string) => {
    setSelectedChannel(displayName);
    // Map display names to schema values for onChange
    const schemaValue = displayName === "Telegram" ? "telegram" : "whatsapp";
    onChange(schemaValue as IOnboardingSchema["deliveryChannel"]);

    // Track delivery channel selection
    posthog.capture("delivery_channel_selected", {
      channel: displayName,
    });
  };

  return (
    <>
      <div className="flex flex-col gap-6 w-full">
        {AVAILABLE_DELIVERY_CHANNELS.map((channel) => (
          <button
            type="button"
            onClick={() => handleChange(channel.name)}
            key={channel.name}
            className="flex items-center gap-3 px-8 py-4 rounded-3xl border border-black"
            style={{
              borderColor: selectedChannel === channel.name
                ? "rgba(27, 27, 27, 0.102)"
                : "#1B1B1B",
              backgroundColor: selectedChannel === channel.name
                ? "#C6D8FF"
                : "#FFFFFF",
            }}
          >
            {channel.icon && (
              <div className="w-[52px] h-[52px] flex-shrink-0">
                <Image
                  src={channel.icon}
                  alt={channel.name}
                  width={52}
                  height={52}
                  className="select-none rounded-full w-full h-full object-cover"
                  unoptimized
                />
              </div>
            )}
            <div className="flex-1 flex flex-col gap-2 text-left">
              <span className="capitalize">{channel.name}</span>
              <p className="font-light text-sm text-gray-600">
                {channel.description}
              </p>
            </div>
          </button>
        ))}
      </div>
    </>
  );
}

export default function OnboardingPage() {
  return (
    <Suspense fallback={<Loading description="Loading onboarding..." />}>
      <OnboardingPageContent />
    </Suspense>
  );
}

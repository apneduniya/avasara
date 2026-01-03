"use client";

import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import posthog from "posthog-js";

import { OnboardingSchema, IOnboardingSchema } from "@/schema/onboarding";
import { trackGA4Event } from "@/lib/analytics";
import SelectableOption from "@/components/common/form/option/selectable-option";
import {
  AVAILABLE_DELIVERY_CHANNELS,
  AVAILABLE_KEY_SKILLS,
  PROFESSIONAL_STATUS,
} from "@/data/default";
import { ProfessionalStatus, KeySkill, DeliveryChannel } from "@/types/default";
import { OnboardingService } from "@/services/onboarding";
import { InviteCodeService } from "@/services/invite-code";
import PrimaryButton from "@/components/common/buttons/primary";
import { cn } from "@/lib/utils";
import MicroCopy from "../micro-copy";
import Image from "next/image";
import { useRouter } from "next/navigation";
import { useQueryClient } from "@tanstack/react-query";
import { authKeys } from "@/hooks/use-auth";

interface OnboardingFormProps {
  user_id: string;
  full_name: string;
  email: string;
  invited_by_user_id?: string | null;
  className?: string;
}

export default function OnboardingForm({
  user_id,
  full_name,
  email,
  invited_by_user_id,
  className = "",
}: OnboardingFormProps) {
  const router = useRouter();
  const queryClient = useQueryClient();

  const [selectedRole, setSelectedRole] = useState<ProfessionalStatus | "">("");
  const [selectedSkills, setSelectedSkills] = useState<KeySkill[]>([]);
  const [selectedChannels, setSelectedChannels] = useState<DeliveryChannel[]>(
    [],
  );
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [touchedFields, setTouchedFields] = useState<{
    role: boolean;
    keySkills: boolean;
    deliveryChannels: boolean;
  }>({
    role: false,
    keySkills: false,
    deliveryChannels: false,
  });

  const onboardingService = new OnboardingService();
  const inviteCodeService = new InviteCodeService();

  const {
    handleSubmit,
    formState: { errors },
    setValue,
  } = useForm<IOnboardingSchema>({
    resolver: zodResolver(OnboardingSchema),
    mode: "onSubmit", // Only validate on submit, not on change
    defaultValues: {
      role: "" as ProfessionalStatus,
      keySkills: [],
      deliveryChannels: [],
    },
  });

  const handleRoleSelect = (role: ProfessionalStatus) => {
    setSelectedRole(role);
    setValue("role", role);
    setTouchedFields((prev) => ({ ...prev, role: true }));

    // Track professional status selection
    posthog.capture("professional_status_selected", {
      professional_status: role,
    });
  };

  const handleSkillToggle = (skill: KeySkill) => {
    // If already selected, allow deselect
    if (selectedSkills.includes(skill)) {
      const newSkills = selectedSkills.filter((s) => s !== skill);
      setSelectedSkills(newSkills);
      setValue(
        "keySkills",
        newSkills.map((s) => s),
      );
      setTouchedFields((prev) => ({ ...prev, keySkills: true }));
      return;
    }

    // Prevent selecting more than 3 skills
    if (selectedSkills.length >= 3) {
      return;
    }

    const newSkills = [...selectedSkills, skill];
    setSelectedSkills(newSkills);
    setValue(
      "keySkills",
      newSkills.map((s) => s),
    );
    setTouchedFields((prev) => ({ ...prev, keySkills: true }));

    // Track skill selection
    posthog.capture("skill_selected", {
      skill: skill,
      total_selected: newSkills.length,
    });
  };

  const handleChannelToggle = (channel: DeliveryChannel) => {
    const isAdding = !selectedChannels.includes(channel);
    const newChannels = isAdding
      ? [...selectedChannels, channel]
      : selectedChannels.filter((c) => c !== channel);
    setSelectedChannels(newChannels);
    setValue("deliveryChannels", newChannels);
    setTouchedFields((prev) => ({ ...prev, deliveryChannels: true }));

    // Track delivery channel selection
    posthog.capture("delivery_channel_selected", {
      channel: channel,
      action: isAdding ? "selected" : "deselected",
      total_selected: newChannels.length,
    });
  };

  const onSubmit = async (data: IOnboardingSchema) => {
    try {
      setIsSubmitting(true);
      setSubmitError(null);
      setTouchedFields({ role: true, keySkills: true, deliveryChannels: true });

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

      const response = await onboardingService.submitOnboarding({
        full_name: full_name,
        email: email,
        professional_status: mapRoleToBackend(data.role),
        key_skills: data.keySkills.map((s) => s),
        delivery_channel: {
          is_telegram: data.deliveryChannels.includes("Telegram"),
          is_mail: data.deliveryChannels.includes("Email"),
          telegram_username: "",
        },
        invited_by_user_id: invited_by_user_id || undefined,
      });

      if (!response.success) {
        setSubmitError(response.error!);
        return;
      }

      // Redeem invite code if one was used (only after successful onboarding)
      if (typeof window !== "undefined") {
        const storedInviteCode = localStorage.getItem("invite_code");
        if (storedInviteCode) {
          try {
            await inviteCodeService.redeemInviteCode(storedInviteCode, email);
            console.log("Invite code redeemed successfully after onboarding");
          } catch (error) {
            // Log but don't fail onboarding if redemption fails
            console.error(
              "Failed to redeem invite code after onboarding:",
              error,
            );
          }
          // Clean up stored invite code
          localStorage.removeItem("invite_code");
        }
        // Clean up inviter_user_id
        localStorage.removeItem("inviter_user_id");
      }

      // Invalidate the cached profile so it refetches with fresh data
      await queryClient.invalidateQueries({
        queryKey: authKeys.profile(user_id),
      });

      // Track onboarding completed event and identify user
      posthog.identify(user_id, {
        email: email,
        name: full_name,
      });
      posthog.capture("onboarding_completed", {
        user_id: user_id,
        email: email,
        professional_status: data.role,
        key_skills: data.keySkills,
        delivery_channels: data.deliveryChannels,
      });

      // Track GA4 onboarding_complete event (business conversion)
      trackGA4Event("onboarding_complete", {
        skills_count: data.keySkills.length,
        professional_status: data.role,
        delivery_channel: data.deliveryChannels.includes("Telegram") ? "telegram" : "email",
      });

      router.push("/auth");
    } catch (error) {
      console.error("Onboarding submission error:", error);
      setSubmitError("Something went wrong. Please try again.");
      posthog.captureException(error);
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className={cn(className)}>
      <form onSubmit={handleSubmit(onSubmit)} className="space-y-8">
        {/* Professional Status Section */}
        <div className="space-y-4">
          <h1 className="text-lg font-bold text-gray-900">I am a</h1>
          <div className="grid xs:grid-cols-2 md:grid-cols-3 gap-3">
            {PROFESSIONAL_STATUS.map((status) => (
              <SelectableOption
                key={status.label}
                selected={selectedRole === status.label}
                onSelect={() => handleRoleSelect(status.label)}
                className="px-4 py-3 text-sm"
              >
                {status.label
                  .replace(/_/g, " ")
                  .replace(/^\w/, (c) => c.toUpperCase())}
              </SelectableOption>
            ))}
          </div>
          {touchedFields.role && errors.role && (
            <p className="text-red-500 text-sm">{errors.role.message}</p>
          )}
        </div>

        {/* Key Skills Section */}
        <div className="space-y-4">
          <h1 className="text-lg font-bold text-gray-900">Top skills</h1>
          <div className="grid xs:grid-cols-2 md:grid-cols-3 gap-3">
            {AVAILABLE_KEY_SKILLS.map((skill) => (
              <SelectableOption
                key={skill.label}
                selected={selectedSkills.includes(skill.label)}
                onSelect={() => handleSkillToggle(skill.label)}
                className="px-4 py-3 text-sm"
                disabled={
                  !selectedSkills.includes(skill.label) &&
                  selectedSkills.length >= 3
                }
              >
                {skill.title}
              </SelectableOption>
            ))}
          </div>
          <MicroCopy text="Select up to 3 skills" />
          {touchedFields.keySkills && errors.keySkills && (
            <p className="text-red-500 text-sm">{errors.keySkills.message}</p>
          )}
        </div>

        {/* Delivery Channels Section */}
        <div className="space-y-4">
          <h1 className="text-lg font-bold text-gray-900">Get notified via</h1>
          <div className="grid grid-cols-1 gap-3">
            {AVAILABLE_DELIVERY_CHANNELS.map((channel) => (
              <SelectableOption
                key={channel.name}
                selected={selectedChannels.includes(channel.name)}
                onSelect={() => handleChannelToggle(channel.name)}
                className="px-4 py-3 text-sm flex items-center gap-4"
                recommended={channel.recommended}
                variant="light"
              >
                <Image
                  src={channel.icon}
                  alt={channel.name}
                  width={32}
                  height={32}
                />
                <div className="flex flex-col gap-1 text-left">
                  <p className="text-sm font-bold">{channel.name}</p>
                  <p className="text-sm font-normal text-gray-500">
                    {channel.description}
                  </p>
                </div>
              </SelectableOption>
            ))}
          </div>
          {touchedFields.deliveryChannels && errors.deliveryChannels && (
            <p className="text-red-500 text-sm">
              {errors.deliveryChannels.message}
            </p>
          )}
        </div>

        {/* Submit Error */}
        {submitError && (
          <div className="bg-red-50 border border-red-200 rounded-lg p-4">
            <p className="text-red-700 text-sm">{submitError}</p>
          </div>
        )}

        {/* Submit Button */}
        <div className="pt-6">
          <PrimaryButton
            type="submit"
            loading={isSubmitting}
            className="w-full flex items-center justify-center gap-2 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            Show my matches
          </PrimaryButton>
        </div>
      </form>
    </div>
  );
}

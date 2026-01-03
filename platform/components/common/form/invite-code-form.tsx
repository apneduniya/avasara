"use client";

import { useRouter } from "next/navigation";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import posthog from "posthog-js";

import { InviteCodeSchema, IInviteCodeSchema } from "@/schema/invite-code";
import { trackGA4Event, getTrafficSource } from "@/lib/analytics";

import { cn } from "@/lib/utils";

import InviteCodeInput from "@/components/common/form/input/invite-code-input";
import PrimaryButton from "../buttons/primary";

export default function InviteCodeForm({
  className = "",
}: {
  className?: string;
}) {
  const router = useRouter();
  const {
    register,
    handleSubmit,
    setError,
    formState: { errors },
  } = useForm<IInviteCodeSchema>({
    resolver: zodResolver(InviteCodeSchema),
  });

  // This function will be called when the form is submitted
  const onSubmit = async (data: IInviteCodeSchema) => {
    try {
      // setIsFormSubmitted(true);

      console.log("inviteCode", data.inviteCode);

      // hard code the invite code to "123456"
      if (data.inviteCode !== "123456") {
        setError("inviteCode", { message: "Invalid invite code" });
        posthog.capture("invite_code_submitted", {
          success: false,
          error: "Invalid invite code",
        });
        return;
      }

      // Track successful invite code submission
      posthog.capture("invite_code_submitted", {
        success: true,
      });

      // Track GA4 sign_up event (business conversion)
      trackGA4Event("sign_up", {
        method: "invite_code",
        source: getTrafficSource(),
      });

      // redirect to the auth page with the invite code
      router.push(`/auth?invite_code=${data.inviteCode}`);
    } catch (error) {
      console.error(error);
      setError("inviteCode", {
        message: "Something went wrong. Contact @thatsmeadarsh",
      });
      posthog.captureException(error);
    }
  };

  return (
    <>
      <div className="flex flex-col gap-4 items-center justify-center w-full mt-1.5">
        <form
          className={cn(
            "flex flex-col gap-4 items-center justify-center select-none",
            className,
          )}
          onSubmit={handleSubmit(onSubmit)}
        >
          <InviteCodeInput register={register} />
          <PrimaryButton type="submit" className="w-full">
            Unlock Access
          </PrimaryButton>
        </form>
        {errors.inviteCode && (
          <p className="text-red-700 text-sm">{errors.inviteCode.message}</p>
        )}
      </div>
    </>
  );
}

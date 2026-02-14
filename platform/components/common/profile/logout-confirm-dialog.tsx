"use client";

import {
    ResponsiveDialog,
    ResponsiveDialogContent,
    ResponsiveDialogDescription,
    ResponsiveDialogFooter,
    ResponsiveDialogHeader,
    ResponsiveDialogTitle,
} from "@/components/ui/responsive-dialog";
import { Button } from "@/components/ui/button";

export default function LogoutConfirmDialog({
    open,
    onOpenChange,
    onConfirm
}: {
    open: boolean;
    onOpenChange: (open: boolean) => void;
    onConfirm: () => void;
}) {
    return (
        <ResponsiveDialog open={open} onOpenChange={onOpenChange}>
            <ResponsiveDialogContent className="max-w-[400px]!">
                <ResponsiveDialogHeader className="px-4 sm:px-0 text-left">
                    <ResponsiveDialogTitle className="text-black">Log out of Avasara?</ResponsiveDialogTitle>
                    <ResponsiveDialogDescription className="text-slate-500">
                        Are you sure you want to log out? You will need to sign in again to access your account.
                    </ResponsiveDialogDescription>
                </ResponsiveDialogHeader>
                <ResponsiveDialogFooter className="mt-4 flex flex-row justify-end gap-2 px-4 sm:px-0 pb-6 sm:pb-0">
                    <Button variant="outline" className="border-slate-200 text-slate-600 hover:bg-slate-50 cursor-pointer flex-1 sm:flex-none" onClick={() => onOpenChange(false)}>
                        Cancel
                    </Button>
                    <Button variant="destructive" className="bg-red-600 hover:bg-red-700 cursor-pointer flex-1 sm:flex-none" onClick={onConfirm}>
                        Logout
                    </Button>
                </ResponsiveDialogFooter>
            </ResponsiveDialogContent>
        </ResponsiveDialog>
    );
}


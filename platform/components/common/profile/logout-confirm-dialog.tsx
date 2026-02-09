"use client";

import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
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
        <Dialog open={open} onOpenChange={onOpenChange}>
            <DialogContent className="max-w-[400px]!">
                <DialogHeader>
                    <DialogTitle className="text-black text-center xs:text-left">Log out of Avasara?</DialogTitle>
                    <DialogDescription className="text-slate-500 text-center xs:text-left">
                        Are you sure you want to log out? You will need to sign in again to access your account.
                    </DialogDescription>
                </DialogHeader>
                <DialogFooter className="mt-4 flex flex-col-reverse xs:flex-row xs:justify-end gap-2 w-full">
                    <Button variant="outline" className="border-slate-200 text-slate-600 hover:bg-slate-50 cursor-pointer w-full xs:w-auto" onClick={() => onOpenChange(false)}>
                        Cancel
                    </Button>
                    <Button variant="destructive" className="bg-red-600 hover:bg-red-700 cursor-pointer w-full xs:w-auto" onClick={onConfirm}>
                        Logout
                    </Button>
                </DialogFooter>
            </DialogContent>
        </Dialog>
    );
}

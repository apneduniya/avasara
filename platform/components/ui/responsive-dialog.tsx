"use client"

import * as React from "react"
import useMediaQuery from "@/hooks/use-media-query"
import {
    Dialog,
    DialogClose,
    DialogContent,
    DialogDescription,
    DialogFooter,
    DialogHeader,
    DialogTitle,
    DialogTrigger,
} from "@/components/ui/dialog"
import {
    Drawer,
    DrawerClose,
    DrawerContent,
    DrawerDescription,
    DrawerFooter,
    DrawerHeader,
    DrawerTitle,
    DrawerTrigger,
} from "@/components/ui/drawer"

const ResponsiveDialogContext = React.createContext<{
    isDesktop: boolean
} | null>(null)

const useResponsiveDialog = () => {
    const context = React.useContext(ResponsiveDialogContext)
    if (!context) {
        throw new Error("useResponsiveDialog must be used within a ResponsiveDialog")
    }
    return context
}

export function ResponsiveDialog({
    children,
    ...props
}: React.ComponentProps<typeof Dialog>) {
    const isDesktop = useMediaQuery("(min-width: 768px)")

    if (isDesktop) {
        return (
            <ResponsiveDialogContext.Provider value={{ isDesktop }}>
                <Dialog {...props}>{children}</Dialog>
            </ResponsiveDialogContext.Provider>
        )
    }

    return (
        <ResponsiveDialogContext.Provider value={{ isDesktop }}>
            <Drawer {...props}>{children}</Drawer>
        </ResponsiveDialogContext.Provider>
    )
}

export function ResponsiveDialogTrigger({
    children,
    ...props
}: React.ComponentProps<typeof DialogTrigger>) {
    const { isDesktop } = useResponsiveDialog()
    const Component = isDesktop ? DialogTrigger : DrawerTrigger

    return <Component {...props}>{children}</Component>
}

export function ResponsiveDialogContent({
    children,
    className,
    ...props
}: React.ComponentProps<typeof DialogContent>) {
    const { isDesktop } = useResponsiveDialog()

    if (isDesktop) {
        return (
            <DialogContent className={className} {...props}>
                {children}
            </DialogContent>
        )
    }

    // eslint-disable-next-line @typescript-eslint/no-unused-vars
    const { showCloseButton, ...drawerProps } = props

    return (
        <DrawerContent className={className} {...drawerProps}>
            {children}
        </DrawerContent>
    )
}


export function ResponsiveDialogHeader({
    children,
    className,
    ...props
}: React.ComponentProps<typeof DialogHeader>) {
    const { isDesktop } = useResponsiveDialog()
    const Component = isDesktop ? DialogHeader : DrawerHeader

    return (
        <Component className={className} {...props}>
            {children}
        </Component>
    )
}

export function ResponsiveDialogTitle({
    children,
    className,
    ...props
}: React.ComponentProps<typeof DialogTitle>) {
    const { isDesktop } = useResponsiveDialog()
    const Component = isDesktop ? DialogTitle : DrawerTitle

    return (
        <Component className={className} {...props}>
            {children}
        </Component>
    )
}

export function ResponsiveDialogDescription({
    children,
    className,
    ...props
}: React.ComponentProps<typeof DialogDescription>) {
    const { isDesktop } = useResponsiveDialog()
    const Component = isDesktop ? DialogDescription : DrawerDescription

    return (
        <Component className={className} {...props}>
            {children}
        </Component>
    )
}

export function ResponsiveDialogFooter({
    children,
    className,
    ...props
}: React.ComponentProps<typeof DialogFooter>) {
    const { isDesktop } = useResponsiveDialog()
    const Component = isDesktop ? DialogFooter : DrawerFooter

    return (
        <Component className={className} {...props}>
            {children}
        </Component>
    )
}

export function ResponsiveDialogClose({
    children,
    ...props
}: React.ComponentProps<typeof DialogClose>) {
    const { isDesktop } = useResponsiveDialog()
    const Component = isDesktop ? DialogClose : DrawerClose

    return <Component {...props}>{children}</Component>
}

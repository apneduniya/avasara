import LogoWithText from "@/components/common/logo/logo-with-text";
import PrimaryButton from "@/components/common/buttons/primary";


export default function Navbar() {
    return (
        <>
            <nav className="pr-8 flex justify-between items-center">
                <LogoWithText className="w-52" />
                <PrimaryButton>
                    Join the beta
                </PrimaryButton>
            </nav>
        </>
    );
}



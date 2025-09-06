import LogoWithText from "@/components/common/logo/logo-with-text";
// import PrimaryButton from "@/components/common/buttons/primary";


export default function Navbar() {
    return (
        <>
            <nav className="p-8 flex justify-between items-center relative z-[9999]">
                <LogoWithText className="w-52" />
            </nav>
        </>
    );
}



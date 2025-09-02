import LogoWithText from "@/components/common/logo/logo-with-text";
import PrimaryButton from "@/components/common/buttons/primary";

export default function Navbar() {
  return (
    <>
      <nav className="w-full bg-white border-b border-gray-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 md:px-8 lg:px-16 xl:px-24 2xl:px-40 flex justify-between items-center gap-4 py-4">
          <LogoWithText className="w-32 sm:w-40 md:w-48 lg:w-52" />
          <PrimaryButton className="text-sm sm:text-base px-3 sm:px-4 py-2 sm:py-2.5">
            Join the beta
          </PrimaryButton>
        </div>
      </nav>
    </>
  );
}

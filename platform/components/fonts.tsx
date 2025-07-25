import { Rubik, Open_Sans } from "next/font/google";


const rubik = Rubik({
    subsets: ["latin"],
    variable: "--font-rubik",
});

const openSans = Open_Sans({
    subsets: ["latin"],
    variable: "--font-open-sans",
});

export const fontClassName = `${rubik.variable} ${openSans.variable} antialiased font-rubik font-open-sans`;


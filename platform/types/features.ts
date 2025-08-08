import { ReactNode } from "react";


export interface IFeatureCard {
    id: string;
    className: string;
    title: string;
    titleColor: string;
    description: string;
    descriptionColor: string;
    children?: ReactNode;
}






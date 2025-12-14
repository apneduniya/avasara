import { InputGroup, InputGroupAddon, InputGroupInput } from "@/components/ui/input-group";
import { IOpportunity } from "@/types/opportunities";
import { SearchIcon } from "lucide-react";


interface OpportunitySearchBarProps {
    searchType: "for-you" | "bounties" | "projects" | "grants" | "events";
    setSearchedOpportunities: React.Dispatch<React.SetStateAction<IOpportunity[]>>;
}

export default function OpportunitySearchBar() {
    return (
        <>
            <InputGroup>
                <InputGroupInput placeholder="Search..." />
                <InputGroupAddon>
                    <SearchIcon className="w-4 h-4 text-black" />
                </InputGroupAddon>
                <InputGroupAddon align="inline-end">12 results</InputGroupAddon>
            </InputGroup>
        </>
    )
}



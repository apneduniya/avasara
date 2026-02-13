"use client";

import { useEffect, useRef, useState, useTransition } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { SearchIcon, SlidersHorizontal, ArrowUpDown } from "lucide-react";

import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import {
    Select,
    SelectContent,
    SelectItem,
    SelectTrigger,
    SelectValue,
} from "@/components/ui/select";
import {
    ResponsiveDialog,
    ResponsiveDialogContent,
    ResponsiveDialogHeader,
    ResponsiveDialogTitle,
    ResponsiveDialogTrigger,
    ResponsiveDialogFooter,
    ResponsiveDialogClose,
} from "@/components/ui/responsive-dialog";
import { Label } from "@/components/ui/label";
import { Badge } from "@/components/ui/badge";
import { Switch } from "@/components/ui/switch";
import { OpportunityTypeFilter } from "@/types/opportunities";
import { useDebounceValue } from "@/hooks/use-debounce";
import { cn } from "@/lib/utils";
import { safeCapture } from "@/lib/posthog-utils";


interface OpportunitySearchFiltersProps {
    type?: OpportunityTypeFilter;
    totalResults?: number;
    isLoading?: boolean;
    isUserSearching?: boolean;
}

export default function OpportunitySearchFilters({ type, totalResults, isLoading, isUserSearching }: OpportunitySearchFiltersProps) {
    const router = useRouter();
    const searchParams = useSearchParams();
    const [isPending, startTransition] = useTransition();
    const searchInputRef = useRef<HTMLInputElement>(null);

    // Local state for immediate UI feedback
    const [query, setQuery] = useState(searchParams.get("q") || "");
    const [location, setLocation] = useState(searchParams.get("location") || "");
    const [remote, setRemote] = useState(searchParams.get("remote") === "true");
    const [minReward, setMinReward] = useState(searchParams.get("min_reward") || "");
    const [maxReward, setMaxReward] = useState(searchParams.get("max_reward") || "");
    const [skills, setSkills] = useState(searchParams.get("skills") || "");
    const [deadline, setDeadline] = useState(searchParams.get("deadline") || "");
    const [sort, setSort] = useState(searchParams.get("sort") || "relevance");

    // Keyboard shortcut to focus search input
    useEffect(() => {
        const handleKeyDown = (event: KeyboardEvent) => {
            // Only trigger if "/" is pressed and not already in an input/textarea
            if (event.key === "/" && event.target instanceof HTMLElement) {
                const targetTag = event.target.tagName.toLowerCase();
                if (targetTag !== "input" && targetTag !== "textarea" && !event.target.isContentEditable) {
                    event.preventDefault();
                    searchInputRef.current?.focus();
                }
            }
        };

        document.addEventListener("keydown", handleKeyDown);
        return () => document.removeEventListener("keydown", handleKeyDown);
    }, []);

    const debouncedQuery = useDebounceValue(query, 500);

    // Sync URL when filters change (except text inputs which are debounced or on apply)
    useEffect(() => {
        const params = new URLSearchParams(searchParams.toString());

        // Update query if changed
        if (debouncedQuery) {
            params.set("q", debouncedQuery);
            // Track search query performance
            safeCapture("opportunity_search_performed", {
                query: debouncedQuery,
                source: "search_bar",
                results_count: totalResults,
                opportunity_type: type,
                sort: sort
            });
        }
        else params.delete("q");

        // Update sort
        if (sort && sort !== "relevance") params.set("sort", sort);
        else params.delete("sort");

        startTransition(() => {
            router.push(`?${params.toString()}`, { scroll: false });
        });
    }, [debouncedQuery, sort]);

    const handleApplyFilters = () => {
        const params = new URLSearchParams(searchParams.toString());
        const filterValues: Record<string, string | boolean> = {
            location,
            remote,
            min_reward: minReward,
            max_reward: maxReward,
            skills,
            deadline: deadline === "all" ? "" : deadline,
        };

        Object.entries(filterValues).forEach(([key, value]) => {
            if (value) params.set(key, String(value));
            else params.delete(key);
        });

        // Track filter application
        safeCapture("opportunity_search_performed", {
            query: query,
            source: "filter_dialog",
            filters: filterValues,
            results_count: totalResults,
            opportunity_type: type,
            sort: sort
        });

        params.delete("page");
        startTransition(() => router.push(`?${params.toString()}`, { scroll: false }));
    };

    const handleClearFilters = () => {
        const fields = [setLocation, setRemote, setMinReward, setMaxReward, setSkills, setDeadline];
        fields.forEach(setter => (setter as any)(""));
        setRemote(false);

        const params = new URLSearchParams(searchParams.toString());
        ["location", "remote", "min_reward", "max_reward", "skills", "deadline", "page"].forEach(k => params.delete(k));

        startTransition(() => router.push(`?${params.toString()}`, { scroll: false }));
    };

    // Count active filters for badge
    const activeFiltersCount = [
        location,
        remote,
        minReward,
        maxReward,
        skills,
        deadline
    ].filter(Boolean).length;

    const getSearchPlaceholder = (type?: OpportunityTypeFilter) => {
        switch (type) {
            case "bounties":
                return "Search for freelance, bounty, and reward opportunities...";
            case "projects":
                return "Search for jobs, internships, and career opportunities...";
            case "grants":
                return "Search for scholarships, grants, and fellowships...";
            case "events":
                return "Search for tech events, hackathons, conferences, and meetups...";
            default:
                return "Search for freelance, jobs, scholarships, tech events, and more...";
        }
    };

    const searchPlaceholder = getSearchPlaceholder(type);

    return (
        <>
            <div className="flex items-center sm:flex-row flex-col gap-2 w-full pb-6 xl:pr-10">
                {/* Search Input */}
                <div className="relative w-full sm:w-auto flex-1">
                    <SearchIcon className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-gray-500" />
                    <Input
                        ref={searchInputRef}
                        type="search"
                        placeholder={searchPlaceholder}
                        value={query}
                        onChange={(e) => setQuery(e.target.value)}
                        className={cn("pl-9 bg-white", !isLoading && isUserSearching && totalResults !== undefined && "pr-24")}
                    />
                    {
                        !isLoading && isUserSearching && totalResults !== undefined && (
                            <div className="absolute right-3 top-1/2 -translate-y-1/2 flex items-center gap-3 pointer-events-none select-none">
                                <div className="text-xs text-gray-400 border-l pl-3 py-1">
                                    {totalResults.toLocaleString()} results
                                </div>
                            </div>
                        )
                    }
                </div>

                <div className="flex items-center gap-2 w-full sm:w-auto">
                    {/* Filters Dialog Trigger */}
                    <ResponsiveDialog>
                        <ResponsiveDialogTrigger asChild className="flex-1">
                            <Button variant="outline" className="gap-2 relative bg-white">
                                <SlidersHorizontal className="h-4 w-4" />
                                <span className="">Filters</span>
                                {activeFiltersCount > 0 && (
                                    <Badge variant="secondary" className="ml-1 px-1.5 py-0 h-5 text-xs bg-blue-primary text-white">
                                        {activeFiltersCount}
                                    </Badge>
                                )}
                            </Button>
                        </ResponsiveDialogTrigger>
                        <ResponsiveDialogContent className="sm:max-w-md">
                            <ResponsiveDialogHeader className="px-4 sm:px-0 text-left">
                                <ResponsiveDialogTitle>Filter Opportunities</ResponsiveDialogTitle>
                            </ResponsiveDialogHeader>
                            <div className="grid gap-4 py-4 px-4 sm:px-0">
                                {[
                                    { id: "location", label: "Location", placeholder: "e.g. San Francisco", value: location, onChange: setLocation },
                                    { id: "skills", label: "Skills", placeholder: "e.g. React, Rust (comma separated)", value: skills, onChange: setSkills },
                                ].map((field) => (
                                    <div key={field.id} className="grid grid-cols-4 items-center gap-4">
                                        <Label htmlFor={field.id} className="text-left sm:text-right text-xs sm:text-sm">{field.label}</Label>
                                        <Input
                                            id={field.id}
                                            placeholder={field.placeholder}
                                            value={field.value}
                                            onChange={(e) => field.onChange(e.target.value)}
                                            className="col-span-3 h-9 text-xs sm:text-sm"
                                        />
                                    </div>
                                ))}

                                <div className="grid grid-cols-4 items-center gap-4">
                                    <Label htmlFor="remote" className="text-left sm:text-right text-xs sm:text-sm">Remote Only</Label>
                                    <div className="col-span-3 flex items-center">
                                        <Switch
                                            id="remote"
                                            checked={remote}
                                            onCheckedChange={setRemote}
                                            className="data-[state=checked]:bg-blue-primary"
                                        />
                                    </div>
                                </div>

                                <div className="grid grid-cols-4 items-center gap-4">
                                    <Label className="text-left sm:text-right text-xs sm:text-sm">Reward</Label>
                                    <div className="col-span-3 flex gap-2">
                                        <Input placeholder="Min" type="number" value={minReward} onChange={(e) => setMinReward(e.target.value)} className="h-9 text-xs sm:text-sm" />
                                        <span className="self-center">-</span>
                                        <Input placeholder="Max" type="number" value={maxReward} onChange={(e) => setMaxReward(e.target.value)} className="h-9 text-xs sm:text-sm" />
                                    </div>
                                </div>

                                <div className="grid grid-cols-4 items-center gap-4">
                                    <Label htmlFor="deadline" className="text-left sm:text-right text-xs sm:text-sm">Deadline</Label>
                                    <div className="col-span-3">
                                        <Select value={deadline} onValueChange={setDeadline}>
                                            <SelectTrigger className="w-full h-9 text-xs sm:text-sm">
                                                <SelectValue placeholder="Any time" />
                                            </SelectTrigger>
                                            <SelectContent>
                                                {[
                                                    { value: "all", label: "Any time" },
                                                    { value: "day", label: "Ending today" },
                                                    { value: "week", label: "Ending this week" },
                                                    { value: "month", label: "Ending this month" },
                                                ].map((opt) => (
                                                    <SelectItem key={opt.value} value={opt.value}>{opt.label}</SelectItem>
                                                ))}
                                            </SelectContent>
                                        </Select>
                                    </div>
                                </div>
                            </div>
                            <ResponsiveDialogFooter className="flex flex-row justify-between w-full px-4 sm:px-0 pb-6 sm:pb-0 gap-2">
                                <Button variant="ghost" onClick={handleClearFilters} className="text-xs sm:text-sm underline">
                                    Clear All
                                </Button>
                                <ResponsiveDialogClose asChild>
                                    <Button
                                        onClick={handleApplyFilters}
                                        className="bg-blue-primary hover:bg-blue-primary/90 cursor-pointer h-9 text-xs sm:text-sm"
                                    >
                                        Apply Filters
                                    </Button>
                                </ResponsiveDialogClose>
                            </ResponsiveDialogFooter>
                        </ResponsiveDialogContent>
                    </ResponsiveDialog>


                    {/* Sort Select */}
                    <Select value={sort} onValueChange={setSort}>
                        <SelectTrigger className="bg-white flex-1">
                            <ArrowUpDown className="mr-2 h-4 w-4 text-gray-500" />
                            <SelectValue placeholder="Sort by" />
                        </SelectTrigger>
                        <SelectContent>
                            {[
                                { value: "relevance", label: "Relevance" },
                                { value: "trending", label: "Trending" },
                                { value: "newest", label: "Newest" },
                                { value: "deadline", label: "Deadline" },
                            ].map((opt) => (
                                <SelectItem key={opt.value} value={opt.value}>{opt.label}</SelectItem>
                            ))}
                        </SelectContent>
                    </Select>
                </div>
            </div>
        </>
    );
}

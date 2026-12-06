import { Search } from "lucide-react";

import { Input } from "@/components/ui/Input";

/** Text input with a search icon, used to filter lists in the browser. */
export function SearchInput({ label, value, onChange, className }) {
  return (
    <div className={className}>
      <div className="relative">
        <Search
          className="pointer-events-none absolute left-3 top-3 h-4 w-4 text-muted-foreground"
          aria-hidden="true"
        />
        <Input
          aria-label={label}
          placeholder={label}
          value={value}
          onChange={(event) => onChange(event.target.value)}
          className="pl-9"
        />
      </div>
    </div>
  );
}

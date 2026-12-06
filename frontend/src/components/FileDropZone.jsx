import { Upload } from "lucide-react";
import { useRef, useState } from "react";

import { Button } from "@/components/ui/Button";
import { cn } from "@/lib/cn";

/**
 * Dashed drag-and-drop area with a "Browse files" button (W-06, W-10).
 * @param {{ title: string, hint: string, accept: string, onFile: (file: File) => void, children?: React.ReactNode }} props
 */
export function FileDropZone({ title, hint, accept, onFile, children }) {
  const input = useRef(null);
  const [isDragging, setIsDragging] = useState(false);

  const handleDrop = (event) => {
    event.preventDefault();
    setIsDragging(false);
    const file = event.dataTransfer.files[0];
    if (file) onFile(file);
  };

  return (
    <div
      onDragOver={(event) => {
        event.preventDefault();
        setIsDragging(true);
      }}
      onDragLeave={() => setIsDragging(false)}
      onDrop={handleDrop}
      className={cn(
        "flex flex-col items-center rounded-xl border-2 border-dashed px-6 py-8 text-center",
        isDragging ? "border-primary bg-accent" : "border-violet-200 bg-card",
      )}
    >
      <span className="flex h-12 w-12 items-center justify-center rounded-full bg-violet-100 text-brand">
        <Upload className="h-5 w-5" aria-hidden="true" />
      </span>
      <p className="mt-3 text-lg font-bold">{title}</p>
      <p className="mt-1 text-sm text-muted-foreground">{hint}</p>
      <input
        ref={input}
        type="file"
        accept={accept}
        className="hidden"
        aria-label={title}
        onChange={(event) => {
          if (event.target.files[0]) onFile(event.target.files[0]);
          event.target.value = "";
        }}
      />
      <Button type="button" variant="brandOutline" className="mt-4" onClick={() => input.current.click()}>
        Browse files
      </Button>
      {children}
    </div>
  );
}

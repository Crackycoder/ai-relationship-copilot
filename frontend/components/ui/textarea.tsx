import * as React from "react";
import { cn } from "@/lib/utils";
export const Textarea = React.forwardRef<HTMLTextAreaElement, React.TextareaHTMLAttributes<HTMLTextAreaElement>>(({ className, ...props }, ref) => <textarea ref={ref} className={cn("w-full resize-none rounded-xl border border-line bg-[#0c0f14] p-3 text-sm leading-6 text-white outline-none placeholder:text-zinc-600 focus:border-lime/60", className)} {...props} />);
Textarea.displayName = "Textarea";


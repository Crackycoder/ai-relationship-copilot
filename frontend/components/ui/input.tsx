import * as React from "react";
import { cn } from "@/lib/utils";
export const Input = React.forwardRef<HTMLInputElement, React.InputHTMLAttributes<HTMLInputElement>>(({ className, ...props }, ref) => <input ref={ref} className={cn("h-11 w-full rounded-xl border border-line bg-[#0c0f14] px-3 text-sm text-white outline-none placeholder:text-zinc-600 focus:border-lime/60", className)} {...props} />);
Input.displayName = "Input";


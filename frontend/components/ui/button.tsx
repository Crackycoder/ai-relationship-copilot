import * as React from "react";
import { cn } from "@/lib/utils";

export interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> { variant?: "primary" | "secondary" | "ghost" | "outline"; size?: "sm" | "md" | "icon"; }
export const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(({ className, variant = "primary", size = "md", ...props }, ref) => (
  <button ref={ref} className={cn("inline-flex items-center justify-center gap-2 rounded-xl font-medium transition disabled:pointer-events-none disabled:opacity-50", variant === "primary" && "bg-lime text-ink hover:bg-[#e4ff92]", variant === "secondary" && "bg-white/10 text-white hover:bg-white/15", variant === "ghost" && "text-zinc-400 hover:bg-white/5 hover:text-white", variant === "outline" && "border border-line bg-transparent text-zinc-200 hover:border-zinc-500", size === "sm" && "h-9 px-3 text-sm", size === "md" && "h-11 px-4 text-sm", size === "icon" && "h-10 w-10", className)} {...props} />
));
Button.displayName = "Button";


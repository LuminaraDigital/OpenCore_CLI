type Props = {
  /** Sidebar / compact mark */
  variant?: "mark" | "full";
  className?: string;
  alt?: string;
};

const SRC = {
  mark: "/logo-mark.png",
  full: "/logo.png",
} as const;

export function Logo({ variant = "mark", className = "h-8 w-8", alt = "Luminara" }: Props) {
  return (
    <img
      src={SRC[variant]}
      alt={alt}
      className={`object-contain ${className}`}
      width={variant === "full" ? 48 : 32}
      height={variant === "full" ? 48 : 32}
      decoding="async"
    />
  );
}

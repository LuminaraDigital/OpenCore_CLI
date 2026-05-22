/** CSS-only gold particle field for welcome screen. */

export function GoldParticles() {
  const particles = Array.from({ length: 24 }, (_, i) => i);

  return (
    <div
      className="pointer-events-none absolute inset-0 overflow-hidden"
      aria-hidden
    >
      {particles.map((i) => (
        <span
          key={i}
          className="particle absolute rounded-full bg-luminara-gold/30"
          style={{
            left: `${(i * 17) % 100}%`,
            top: `${(i * 23) % 100}%`,
            width: `${4 + (i % 5)}px`,
            height: `${4 + (i % 5)}px`,
            animationDelay: `${(i % 8) * 0.4}s`,
            animationDuration: `${5 + (i % 4)}s`,
          }}
        />
      ))}
    </div>
  );
}

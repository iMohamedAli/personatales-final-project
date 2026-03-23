"use client";

type StepStatus = "pending" | "processing" | "completed" | "failed";

interface Step {
  id: string;
  label: string;
  description: string;
  status: StepStatus;
  icon: string;
}

interface StepperProps {
  steps: Step[];
}

const STATUS_CONFIG: Record<
  StepStatus,
  {
    bg: string;
    border: string;
    labelColor: string;
    badge: string;
    badgeText: string;
    symbol: string;
  }
> = {
  pending: {
    bg: "rgba(200,180,240,0.1)",
    border: "rgba(200,180,240,0.3)",
    labelColor: "#b0a0cc",
    badge: "rgba(200,180,240,0.15)",
    badgeText: "#b0a0cc",
    symbol: "○",
  },
  processing: {
    bg: "rgba(124,58,237,0.08)",
    border: "rgba(124,58,237,0.35)",
    labelColor: "#7c3aed",
    badge: "rgba(124,58,237,0.12)",
    badgeText: "#7c3aed",
    symbol: "◌",
  },
  completed: {
    bg: "rgba(52,211,153,0.07)",
    border: "rgba(52,211,153,0.35)",
    labelColor: "#065f46",
    badge: "rgba(52,211,153,0.12)",
    badgeText: "#065f46",
    symbol: "✓",
  },
  failed: {
    bg: "rgba(239,68,68,0.07)",
    border: "rgba(239,68,68,0.35)",
    labelColor: "#b91c1c",
    badge: "rgba(239,68,68,0.1)",
    badgeText: "#b91c1c",
    symbol: "✕",
  },
};

export function Stepper({ steps }: StepperProps) {
  return (
    <div
      style={{
        width: "100%",
        fontFamily: "'Georgia', 'Times New Roman', serif",
      }}
    >
      <style>{`
        @keyframes spinRing {
          from { transform: rotate(0deg); }
          to   { transform: rotate(360deg); }
        }
        @keyframes pulseGlow {
          0%, 100% { box-shadow: 0 0 0 0 rgba(124,58,237,0.25); }
          50%       { box-shadow: 0 0 0 8px rgba(124,58,237,0); }
        }
        @keyframes connectorFill {
          from { height: 0%; }
          to   { height: 100%; }
        }
        .step-processing .step-ring {
          animation: pulseGlow 1.8s ease-in-out infinite;
        }
        .step-processing .spin-arc {
          animation: spinRing 1.2s linear infinite;
        }
        .step-row {
          transition: opacity 0.4s ease;
        }
      `}</style>

      <div style={{ display: "flex", flexDirection: "column", gap: "0" }}>
        {steps.map((step, index) => {
          const cfg = STATUS_CONFIG[step.status];
          const isLast = index === steps.length - 1;
          const nextActive = !isLast && steps[index + 1].status !== "pending";

          return (
            <div
              key={step.id}
              className={`step-row ${step.status === "processing" ? "step-processing" : ""}`}
              style={{
                opacity: step.status === "pending" ? 0.45 : 1,
                display: "flex",
                gap: "0",
              }}
            >
              {/* Left column: icon + connector */}
              <div
                style={{
                  display: "flex",
                  flexDirection: "column",
                  alignItems: "center",
                  width: "56px",
                  flexShrink: 0,
                }}
              >
                {/* Icon circle */}
                <div
                  className="step-ring"
                  style={{
                    width: "48px",
                    height: "48px",
                    borderRadius: "50%",
                    background: cfg.bg,
                    border: `2px solid ${cfg.border}`,
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "center",
                    position: "relative",
                    flexShrink: 0,
                    zIndex: 1,
                  }}
                >
                  {/* Spinning arc for processing */}
                  {step.status === "processing" && (
                    <div
                      className="spin-arc"
                      style={{
                        position: "absolute",
                        inset: "-4px",
                        borderRadius: "50%",
                        border: "2.5px solid transparent",
                        borderTopColor: "#7c3aed",
                        borderRightColor: "#c084fc",
                      }}
                    />
                  )}

                  {/* Step emoji icon */}
                  <span style={{ fontSize: "20px", lineHeight: 1 }}>
                    {step.icon}
                  </span>

                  {/* Status symbol badge */}
                  <div
                    style={{
                      position: "absolute",
                      bottom: "-4px",
                      right: "-4px",
                      width: "18px",
                      height: "18px",
                      borderRadius: "50%",
                      background: cfg.badge,
                      border: `1.5px solid ${cfg.border}`,
                      display: "flex",
                      alignItems: "center",
                      justifyContent: "center",
                      fontSize: "9px",
                      fontWeight: "900",
                      color: cfg.labelColor,
                      lineHeight: 1,
                    }}
                  >
                    {cfg.symbol}
                  </div>
                </div>

                {/* Connector */}
                {!isLast && (
                  <div
                    style={{
                      width: "2px",
                      flex: 1,
                      minHeight: "32px",
                      margin: "4px 0",
                      background: nextActive
                        ? "linear-gradient(to bottom, rgba(124,58,237,0.5), rgba(192,132,252,0.15))"
                        : "rgba(200,180,240,0.2)",
                      borderRadius: "1px",
                    }}
                  />
                )}
              </div>

              {/* Right column: content */}
              <div
                style={{
                  flex: 1,
                  paddingBottom: isLast ? "0" : "24px",
                  paddingLeft: "16px",
                  paddingTop: "6px",
                }}
              >
                <div
                  style={{
                    background: cfg.bg,
                    border: `1px solid ${cfg.border}`,
                    borderRadius: "14px",
                    padding: "14px 18px",
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "flex-start",
                    gap: "12px",
                  }}
                >
                  <div>
                    <h3
                      style={{
                        fontSize: "1rem",
                        fontWeight: "700",
                        color:
                          step.status === "pending" ? "#b0a0cc" : "#2d1f4e",
                        margin: "0 0 4px",
                        fontFamily: "'Georgia', serif",
                        letterSpacing: "-0.01em",
                      }}
                    >
                      {step.label}
                    </h3>
                    <p
                      style={{
                        fontSize: "0.8rem",
                        color: "#9080b0",
                        margin: 0,
                        fontFamily: "'Lato', Georgia, sans-serif",
                        fontWeight: "300",
                        lineHeight: "1.5",
                      }}
                    >
                      {step.description}
                    </p>
                  </div>

                  {/* Status badge */}
                  <div
                    style={{
                      flexShrink: 0,
                      padding: "4px 12px",
                      borderRadius: "20px",
                      background: cfg.badge,
                      border: `1px solid ${cfg.border}`,
                      fontSize: "0.7rem",
                      fontWeight: "700",
                      color: cfg.labelColor,
                      fontFamily: "'Lato', sans-serif",
                      letterSpacing: "0.06em",
                      textTransform: "uppercase",
                      whiteSpace: "nowrap",
                    }}
                  >
                    {step.status}
                  </div>
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

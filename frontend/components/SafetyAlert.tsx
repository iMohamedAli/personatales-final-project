"use client";

interface SafetyAlertProps {
  message?: string;
  onEdit: () => void;
}

export function SafetyAlert({ message, onEdit }: SafetyAlertProps) {
  return (
    <div
      style={{
        background:
          "linear-gradient(135deg, rgba(239,68,68,0.06) 0%, rgba(251,191,36,0.08) 100%)",
        border: "1.5px solid rgba(239,68,68,0.25)",
        borderRadius: "20px",
        padding: "24px 28px",
        fontFamily: "'Georgia', 'Times New Roman', serif",
        position: "relative",
        overflow: "hidden",
      }}
    >
      <style>{`
        @keyframes warnPulse {
          0%, 100% { box-shadow: 0 0 0 0 rgba(239,68,68,0.2); }
          50%       { box-shadow: 0 0 0 8px rgba(239,68,68,0); }
        }
        .warn-icon {
          animation: warnPulse 2.5s ease-in-out infinite;
        }
        .edit-btn {
          background: linear-gradient(135deg, #dc2626, #ef4444);
          color: white;
          border: none;
          border-radius: 50px;
          padding: 10px 24px;
          font-size: 0.88rem;
          font-weight: 700;
          font-family: 'Lato', Georgia, sans-serif;
          cursor: pointer;
          letter-spacing: 0.01em;
          transition: all 0.2s ease;
          box-shadow: 0 4px 14px rgba(220,38,38,0.3);
        }
        .edit-btn:hover {
          transform: translateY(-2px);
          box-shadow: 0 8px 20px rgba(220,38,38,0.4);
        }
      `}</style>

      {/* Decorative top stripe */}
      <div
        style={{
          position: "absolute",
          top: 0,
          left: 0,
          right: 0,
          height: "3px",
          background: "linear-gradient(90deg, #dc2626, #f59e0b, #dc2626)",
          borderRadius: "20px 20px 0 0",
        }}
      />

      <div style={{ display: "flex", gap: "18px", alignItems: "flex-start" }}>
        {/* Icon */}
        <div
          className="warn-icon"
          style={{
            width: "48px",
            height: "48px",
            borderRadius: "50%",
            background: "rgba(239,68,68,0.1)",
            border: "2px solid rgba(239,68,68,0.3)",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            fontSize: "22px",
            flexShrink: 0,
          }}
        >
          ⚠
        </div>

        {/* Content */}
        <div style={{ flex: 1 }}>
          <h3
            style={{
              fontSize: "1rem",
              fontWeight: "700",
              color: "#7f1d1d",
              margin: "0 0 8px",
              fontFamily: "'Georgia', serif",
              letterSpacing: "-0.01em",
            }}
          >
            Content Review Needed
          </h3>

          <p
            style={{
              fontSize: "0.88rem",
              color: "#92400e",
              margin: "0 0 18px",
              lineHeight: "1.65",
              fontFamily: "'Lato', Georgia, sans-serif",
              fontWeight: "300",
            }}
          >
            {message ??
              "Our safety system detected some content that might not be suitable for your child. No worries — please adjust your story request and we'll create something perfect instead."}
          </p>

          <button className="edit-btn" onClick={onEdit}>
            Edit Your Story Request
          </button>
        </div>
      </div>
    </div>
  );
}

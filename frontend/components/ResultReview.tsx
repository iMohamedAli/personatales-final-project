"use client";

import { useState } from "react";
import { SafetyAlert } from "@/components/SafetyAlert";

interface ResultReviewProps {
  childName: string;
  story: string;
  onApprove: (approved: boolean) => void;
  onEditPrompt: () => void;
  showSafetyAlert?: boolean;
}

export function ResultReview({
  childName,
  story,
  onApprove,
  onEditPrompt,
  showSafetyAlert = false,
}: ResultReviewProps) {
  const [approved, setApproved] = useState(false);

  return (
    <section
      style={{
        minHeight: "100vh",
        background:
          "linear-gradient(160deg, #fdf6ec 0%, #f0e6ff 45%, #fce8d5 100%)",
        padding: "64px 24px",
        fontFamily: "'Georgia', 'Times New Roman', serif",
        position: "relative",
        overflow: "hidden",
      }}
    >
      <style>{`
        @import url('https://fonts.googleapis.com/css2?family=Playfair+Display:ital,wght@0,700;0,900;1,700&family=Lato:wght@300;400;700&display=swap');

        @keyframes floatStar {
          0%, 100% { transform: translateY(0px) rotate(0deg); }
          50%       { transform: translateY(-10px) rotate(12deg); }
        }
        @keyframes fadeUp {
          from { opacity: 0; transform: translateY(20px); }
          to   { opacity: 1; transform: translateY(0); }
        }
        @keyframes checkPop {
          0%   { transform: scale(0.8); }
          60%  { transform: scale(1.15); }
          100% { transform: scale(1); }
        }
        .rr-float-a { animation: floatStar 4s ease-in-out infinite; }
        .rr-float-b { animation: floatStar 5.5s ease-in-out infinite; animation-delay: 1s; }
        .rr-float-c { animation: floatStar 3.5s ease-in-out infinite; animation-delay: 2s; }
        .rr-section { animation: fadeUp 0.6s ease both; }
        .rr-card    { animation: fadeUp 0.6s ease both; animation-delay: 0.15s; }
        .rr-actions { animation: fadeUp 0.6s ease both; animation-delay: 0.3s; }

        .approve-btn {
          flex: 1;
          background: linear-gradient(135deg, #7c3aed 0%, #a855f7 100%);
          color: white;
          border: none;
          border-radius: 50px;
          padding: 18px 36px;
          font-size: 1.05rem;
          font-weight: 700;
          font-family: 'Lato', sans-serif;
          cursor: pointer;
          box-shadow: 0 8px 28px rgba(124,58,237,0.35);
          transition: all 0.25s ease;
          letter-spacing: 0.01em;
        }
        .approve-btn:hover:not(:disabled) {
          transform: translateY(-2px);
          box-shadow: 0 12px 36px rgba(124,58,237,0.45);
        }
        .approve-btn:disabled {
          opacity: 0.4;
          cursor: not-allowed;
          box-shadow: none;
        }

        .custom-checkbox {
          appearance: none;
          -webkit-appearance: none;
          width: 22px;
          height: 22px;
          border-radius: 6px;
          border: 2px solid rgba(124,58,237,0.4);
          background: white;
          cursor: pointer;
          transition: all 0.2s ease;
          flex-shrink: 0;
          margin-top: 2px;
          position: relative;
        }
        .custom-checkbox:checked {
          background: linear-gradient(135deg, #7c3aed, #a855f7);
          border-color: #7c3aed;
          animation: checkPop 0.3s ease;
        }
        .custom-checkbox:checked::after {
          content: '';
          position: absolute;
          left: 5px;
          top: 2px;
          width: 8px;
          height: 12px;
          border: 2.5px solid white;
          border-top: none;
          border-left: none;
          transform: rotate(45deg);
        }
        .custom-checkbox:hover:not(:checked) {
          border-color: rgba(124,58,237,0.7);
          background: rgba(124,58,237,0.04);
        }
      `}</style>

      {/* Background blobs */}
      <div
        style={{
          position: "absolute",
          top: "-80px",
          right: "-60px",
          width: "300px",
          height: "300px",
          borderRadius: "50%",
          background:
            "radial-gradient(circle, rgba(192,132,252,0.15) 0%, transparent 70%)",
          pointerEvents: "none",
        }}
      />
      <div
        style={{
          position: "absolute",
          bottom: "-60px",
          left: "-80px",
          width: "280px",
          height: "280px",
          borderRadius: "50%",
          background:
            "radial-gradient(circle, rgba(245,158,11,0.1) 0%, transparent 70%)",
          pointerEvents: "none",
        }}
      />

      {/* Floating accent marks */}
      <div
        className="rr-float-a"
        style={{
          position: "absolute",
          top: "6%",
          left: "5%",
          fontSize: "22px",
          color: "#f59e0b",
          opacity: 0.7,
          pointerEvents: "none",
        }}
      >
        ✦
      </div>
      <div
        className="rr-float-b"
        style={{
          position: "absolute",
          top: "10%",
          right: "6%",
          fontSize: "16px",
          color: "#a855f7",
          opacity: 0.6,
          pointerEvents: "none",
        }}
      >
        ◆
      </div>
      <div
        className="rr-float-c"
        style={{
          position: "absolute",
          bottom: "10%",
          right: "8%",
          fontSize: "20px",
          color: "#f59e0b",
          opacity: 0.5,
          pointerEvents: "none",
        }}
      >
        ✦
      </div>

      <div
        style={{
          maxWidth: "760px",
          margin: "0 auto",
          position: "relative",
          zIndex: 10,
        }}
      >
        {/* Header */}
        <div
          className="rr-section"
          style={{ textAlign: "center", marginBottom: "44px" }}
        >
          <div
            style={{
              display: "inline-flex",
              alignItems: "center",
              gap: "10px",
              background: "rgba(245,158,11,0.1)",
              border: "1.5px solid rgba(245,158,11,0.3)",
              borderRadius: "50px",
              padding: "6px 20px",
              marginBottom: "20px",
            }}
          >
            <span style={{ fontSize: "16px" }}>✦</span>
            <span
              style={{
                fontSize: "0.8rem",
                fontWeight: "700",
                color: "#b45309",
                fontFamily: "'Lato', sans-serif",
                letterSpacing: "0.1em",
                textTransform: "uppercase",
              }}
            >
              Story Ready
            </span>
            <span style={{ fontSize: "16px" }}>✦</span>
          </div>

          <h2
            style={{
              fontSize: "clamp(2rem, 5vw, 3rem)",
              fontWeight: "900",
              fontFamily: "'Playfair Display', Georgia, serif",
              color: "#2d1f4e",
              marginBottom: "12px",
              letterSpacing: "-0.02em",
              lineHeight: 1.1,
            }}
          >
            {childName}'s Story is Ready!
          </h2>
          <p
            style={{
              fontSize: "1rem",
              color: "#7a6a9e",
              fontFamily: "'Lato', sans-serif",
              fontWeight: "300",
              lineHeight: "1.6",
              maxWidth: "480px",
              margin: "0 auto",
            }}
          >
            Please review the story below before we generate the illustrations
            and narration.
          </p>
        </div>

        {/* Safety Alert */}
        {showSafetyAlert && (
          <div style={{ marginBottom: "24px" }}>
            <SafetyAlert onEdit={onEditPrompt} />
          </div>
        )}

        {/* Story Preview Card */}
        <div
          className="rr-card"
          style={{
            background: "white",
            borderRadius: "24px",
            boxShadow:
              "0 16px 48px rgba(100,60,180,0.1), 0 4px 16px rgba(0,0,0,0.06)",
            border: "1px solid rgba(200,180,240,0.4)",
            overflow: "hidden",
            marginBottom: "24px",
          }}
        >
          {/* Card top stripe */}
          <div
            style={{
              height: "4px",
              background:
                "linear-gradient(90deg, #c084fc, #f59e0b, #34d399, #60a5fa)",
            }}
          />

          <div style={{ padding: "32px" }}>
            {/* Card title */}
            <div
              style={{
                display: "flex",
                alignItems: "center",
                gap: "10px",
                marginBottom: "24px",
                paddingBottom: "18px",
                borderBottom: "1px dashed rgba(200,160,80,0.3)",
              }}
            >
              <div
                style={{
                  width: "36px",
                  height: "36px",
                  borderRadius: "10px",
                  background: "rgba(124,58,237,0.1)",
                  border: "1.5px solid rgba(124,58,237,0.25)",
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                  fontSize: "18px",
                }}
              >
                📖
              </div>
              <h3
                style={{
                  fontSize: "1.1rem",
                  fontWeight: "700",
                  color: "#2d1f4e",
                  margin: 0,
                  fontFamily: "'Playfair Display', Georgia, serif",
                }}
              >
                Story Preview
              </h3>
            </div>

            {/* Story text */}
            <div
              style={{
                background: "linear-gradient(135deg, #fdfbf7 0%, #fef9f0 100%)",
                borderRadius: "14px",
                border: "1px solid rgba(245,200,100,0.25)",
                padding: "24px 28px",
                marginBottom: "28px",
                position: "relative",
              }}
            >
              {/* Decorative quote */}
              <div
                style={{
                  fontSize: "72px",
                  lineHeight: "0.5",
                  color: "#f59e0b",
                  opacity: 0.2,
                  fontFamily: "Georgia, serif",
                  position: "absolute",
                  top: "16px",
                  left: "16px",
                  userSelect: "none",
                }}
              >
                "
              </div>

              <p
                style={{
                  fontSize: "1rem",
                  lineHeight: "1.9",
                  color: "#2d1f4e",
                  whiteSpace: "pre-wrap",
                  margin: 0,
                  fontFamily: "'Georgia', serif",
                  paddingLeft: "8px",
                }}
              >
                {story}
              </p>
            </div>

            {/* Approval checkbox */}
            <div
              style={{
                borderTop: "1px solid rgba(200,180,240,0.3)",
                paddingTop: "24px",
              }}
            >
              <label
                style={{
                  display: "flex",
                  alignItems: "flex-start",
                  gap: "14px",
                  cursor: "pointer",
                }}
              >
                <input
                  type="checkbox"
                  checked={approved}
                  onChange={(e) => {
                    setApproved(e.target.checked);
                  }}
                  className="custom-checkbox"
                />
                <div>
                  <span
                    style={{
                      fontSize: "0.95rem",
                      fontWeight: "700",
                      color: "#2d1f4e",
                      fontFamily: "'Lato', sans-serif",
                      display: "block",
                      marginBottom: "4px",
                      transition: "color 0.2s",
                    }}
                  >
                    I've reviewed this story and it's appropriate for my child
                  </span>
                  <span
                    style={{
                      fontSize: "0.82rem",
                      color: "#9080b0",
                      fontFamily: "'Lato', sans-serif",
                      fontWeight: "300",
                      lineHeight: "1.5",
                      display: "block",
                    }}
                  >
                    By checking this, you allow us to proceed with generating
                    illustrations and voice narration.
                  </span>
                </div>
              </label>
            </div>
          </div>
        </div>

        {/* Action buttons */}
        <div
          className="rr-actions"
          style={{ display: "flex", flexDirection: "column", gap: "12px" }}
        >
          <div style={{ display: "flex", gap: "12px" }}>
            <button
              className="approve-btn"
              onClick={() => onApprove(approved)}
              disabled={!approved}
            >
              Proceed to Storybook →
            </button>
          </div>

          {!approved && (
            <p
              style={{
                textAlign: "center",
                fontSize: "0.8rem",
                color: "#a090c0",
                fontFamily: "'Lato', sans-serif",
                margin: "4px 0 0",
                fontStyle: "italic",
              }}
            >
              Please review and approve the story to continue
            </p>
          )}
        </div>
      </div>
    </section>
  );
}

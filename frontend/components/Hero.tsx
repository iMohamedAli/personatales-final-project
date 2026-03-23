"use client";

interface HeroProps {
  onGetStarted: () => void;
}

export function Hero({ onGetStarted }: HeroProps) {
  return (
    <section
      style={{
        minHeight: "100vh",
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        justifyContent: "center",
        padding: "80px 24px",
        background:
          "linear-gradient(160deg, #fdf6ec 0%, #f0e6ff 45%, #fce8d5 100%)",
        position: "relative",
        overflow: "hidden",
        fontFamily: "'Georgia', 'Times New Roman', serif",
      }}
    >
      <style>{`
        @import url('https://fonts.googleapis.com/css2?family=Playfair+Display:ital,wght@0,700;0,900;1,700&family=Lato:wght@300;400;700&display=swap');

        @keyframes floatA {
          0%, 100% { transform: translateY(0px) rotate(0deg); }
          50%       { transform: translateY(-12px) rotate(10deg); }
        }
        @keyframes floatB {
          0%, 100% { transform: translateY(0px) rotate(0deg); }
          50%       { transform: translateY(-8px) rotate(-8deg); }
        }
        @keyframes shimmer {
          0%   { opacity: 0.5; }
          50%  { opacity: 1; }
          100% { opacity: 0.5; }
        }
        @keyframes staggerIn {
          from { opacity: 0; transform: translateY(24px); }
          to   { opacity: 1; transform: translateY(0); }
        }
        @keyframes scaleIn {
          from { opacity: 0; transform: scale(0.92); }
          to   { opacity: 1; transform: scale(1); }
        }
        .hero-star { position: absolute; pointer-events: none; user-select: none; }
        .hero-star-a { animation: floatA 4s ease-in-out infinite; }
        .hero-star-b { animation: floatB 5s ease-in-out infinite; }
        .hero-star-c { animation: floatA 6s ease-in-out infinite; animation-delay: 1s; }
        .hero-star-d { animation: floatB 3.5s ease-in-out infinite; animation-delay: 0.5s; }
        .hero-star-e { animation: floatA 4.5s ease-in-out infinite; animation-delay: 2s; }

        .hero-title {
          animation: staggerIn 0.7s ease both;
          animation-delay: 0.1s;
        }
        .hero-subtitle {
          animation: staggerIn 0.7s ease both;
          animation-delay: 0.25s;
        }
        .hero-body {
          animation: staggerIn 0.7s ease both;
          animation-delay: 0.4s;
        }
        .hero-pills {
          animation: staggerIn 0.7s ease both;
          animation-delay: 0.55s;
        }
        .hero-cta {
          animation: scaleIn 0.6s ease both;
          animation-delay: 0.7s;
        }
        .hero-trust {
          animation: staggerIn 0.6s ease both;
          animation-delay: 0.85s;
        }

        .cta-btn {
          background: linear-gradient(135deg, #7c3aed 0%, #a855f7 100%);
          color: white;
          border: none;
          border-radius: 50px;
          padding: 18px 48px;
          font-size: 1.1rem;
          font-weight: 700;
          font-family: 'Lato', sans-serif;
          letter-spacing: 0.02em;
          cursor: pointer;
          box-shadow: 0 8px 28px rgba(124,58,237,0.4), 0 2px 8px rgba(0,0,0,0.1);
          transition: all 0.25s ease;
          position: relative;
          overflow: hidden;
        }
        .cta-btn::before {
          content: '';
          position: absolute;
          inset: 0;
          background: linear-gradient(135deg, rgba(255,255,255,0.15), transparent);
          border-radius: 50px;
        }
        .cta-btn:hover {
          transform: translateY(-3px);
          box-shadow: 0 14px 36px rgba(124,58,237,0.5), 0 4px 12px rgba(0,0,0,0.12);
        }
        .cta-btn:active { transform: translateY(-1px); }

        .pill {
          transition: all 0.2s ease;
        }
        .pill:hover {
          transform: translateY(-2px);
          box-shadow: 0 4px 12px rgba(0,0,0,0.1);
        }
      `}</style>

      {/* Floating background blobs */}
      <div
        style={{
          position: "absolute",
          top: "-60px",
          left: "-80px",
          width: "320px",
          height: "320px",
          borderRadius: "50%",
          background:
            "radial-gradient(circle, rgba(192,132,252,0.18) 0%, transparent 70%)",
          pointerEvents: "none",
        }}
      />
      <div
        style={{
          position: "absolute",
          bottom: "-80px",
          right: "-60px",
          width: "360px",
          height: "360px",
          borderRadius: "50%",
          background:
            "radial-gradient(circle, rgba(245,158,11,0.12) 0%, transparent 70%)",
          pointerEvents: "none",
        }}
      />
      <div
        style={{
          position: "absolute",
          top: "40%",
          left: "-40px",
          width: "200px",
          height: "200px",
          borderRadius: "50%",
          background:
            "radial-gradient(circle, rgba(52,211,153,0.08) 0%, transparent 70%)",
          pointerEvents: "none",
        }}
      />

      {/* Floating stars (CSS-drawn diamonds / stars) */}
      <div
        className="hero-star hero-star-a"
        style={{
          top: "8%",
          left: "6%",
          fontSize: "28px",
          color: "#f59e0b",
          opacity: 0.8,
        }}
      >
        ✦
      </div>
      <div
        className="hero-star hero-star-b"
        style={{
          top: "14%",
          right: "8%",
          fontSize: "20px",
          color: "#a855f7",
          opacity: 0.7,
        }}
      >
        ✦
      </div>
      <div
        className="hero-star hero-star-c"
        style={{
          bottom: "18%",
          left: "10%",
          fontSize: "16px",
          color: "#f59e0b",
          opacity: 0.6,
        }}
      >
        ◆
      </div>
      <div
        className="hero-star hero-star-d"
        style={{
          bottom: "12%",
          right: "12%",
          fontSize: "22px",
          color: "#a855f7",
          opacity: 0.5,
        }}
      >
        ✦
      </div>
      <div
        className="hero-star hero-star-e"
        style={{
          top: "50%",
          right: "5%",
          fontSize: "12px",
          color: "#f59e0b",
          opacity: 0.6,
        }}
      >
        ◆
      </div>
      <div
        className="hero-star hero-star-b"
        style={{
          top: "35%",
          left: "4%",
          fontSize: "10px",
          color: "#7c3aed",
          opacity: 0.5,
        }}
      >
        ✦
      </div>

      {/* Main content */}
      <div
        style={{
          position: "relative",
          zIndex: 10,
          textAlign: "center",
          maxWidth: "680px",
        }}
      >
        {/* Brand lockup */}
        <div className="hero-title" style={{ marginBottom: "28px" }}>
          <div
            style={{
              display: "inline-block",
              background: "linear-gradient(135deg, #7c3aed, #f59e0b, #a855f7)",
              WebkitBackgroundClip: "text",
              WebkitTextFillColor: "transparent",
              backgroundClip: "text",
              fontSize: "clamp(2.8rem, 8vw, 4.2rem)",
              fontWeight: "900",
              fontFamily: "'Playfair Display', Georgia, serif",
              letterSpacing: "-0.02em",
              lineHeight: 1,
              marginBottom: "6px",
            }}
          >
            PersonaTales
          </div>
          <div
            style={{
              fontSize: "1rem",
              color: "#9080b0",
              fontFamily: "'Lato', sans-serif",
              fontWeight: "300",
              letterSpacing: "0.18em",
              textTransform: "uppercase",
            }}
          >
            Magic Stories, Just for You
          </div>
        </div>

        {/* Decorative rule */}
        <div
          className="hero-subtitle"
          style={{
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            gap: "12px",
            marginBottom: "28px",
          }}
        >
          <div
            style={{
              height: "1px",
              width: "60px",
              background: "linear-gradient(90deg, transparent, #c084fc)",
            }}
          />
          <span style={{ color: "#f59e0b", fontSize: "18px" }}>◆</span>
          <div
            style={{
              height: "1px",
              width: "60px",
              background: "linear-gradient(90deg, #c084fc, transparent)",
            }}
          />
        </div>

        {/* Main heading */}
        <h1
          className="hero-body"
          style={{
            fontSize: "clamp(1.8rem, 5vw, 2.8rem)",
            fontWeight: "700",
            fontFamily: "'Playfair Display', Georgia, serif",
            color: "#2d1f4e",
            lineHeight: "1.25",
            marginBottom: "20px",
            letterSpacing: "-0.01em",
          }}
        >
          Create Magical Stories
          <br />
          <span
            style={{
              background: "linear-gradient(135deg, #7c3aed, #f59e0b)",
              WebkitBackgroundClip: "text",
              WebkitTextFillColor: "transparent",
              backgroundClip: "text",
            }}
          >
            For Your Child
          </span>
        </h1>

        {/* Subheading */}
        <p
          className="hero-body"
          style={{
            fontSize: "1.05rem",
            color: "#6b5a8a",
            lineHeight: "1.75",
            marginBottom: "36px",
            fontFamily: "'Lato', sans-serif",
            fontWeight: "300",
            maxWidth: "520px",
            margin: "0 auto 36px",
          }}
        >
          Generate personalized, beautifully illustrated storybooks featuring
          your child as the hero — with AI-powered narration that turns every
          bedtime into an unforgettable adventure.
        </p>

        {/* Feature pills */}
        <div
          className="hero-pills"
          style={{
            display: "flex",
            flexWrap: "wrap",
            justifyContent: "center",
            gap: "10px",
            marginBottom: "44px",
          }}
        >
          {[
            {
              label: "AI-Powered Stories",
              bg: "rgba(124,58,237,0.08)",
              border: "rgba(124,58,237,0.25)",
              color: "#7c3aed",
            },
            {
              label: "Custom Illustrations",
              bg: "rgba(245,158,11,0.08)",
              border: "rgba(245,158,11,0.25)",
              color: "#b45309",
            },
            {
              label: "AI Narration",
              bg: "rgba(52,211,153,0.08)",
              border: "rgba(52,211,153,0.3)",
              color: "#065f46",
            },
          ].map((pill) => (
            <div
              key={pill.label}
              className="pill"
              style={{
                padding: "8px 18px",
                background: pill.bg,
                border: `1.5px solid ${pill.border}`,
                borderRadius: "50px",
                fontSize: "0.85rem",
                fontWeight: "700",
                fontFamily: "'Lato', sans-serif",
                color: pill.color,
                letterSpacing: "0.01em",
              }}
            >
              {pill.label}
            </div>
          ))}
        </div>

        {/* CTA */}
        <div className="hero-cta">
          <button className="cta-btn" onClick={onGetStarted}>
            Create Your First Story
          </button>
        </div>

        {/* Trust line */}
        <p
          className="hero-trust"
          style={{
            marginTop: "36px",
            fontSize: "0.8rem",
            color: "#a090c0",
            fontFamily: "'Lato', sans-serif",
            letterSpacing: "0.04em",
          }}
        >
          Safe for kids&nbsp;&nbsp;·&nbsp;&nbsp;Parent-approved
          content&nbsp;&nbsp;·&nbsp;&nbsp;No account needed
        </p>
      </div>
    </section>
  );
}

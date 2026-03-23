"use client";

import { useState, useRef, useCallback } from "react";
import { AudioPlayer } from "@/components/AudioPlayer";

interface PageContent {
  text: string;
  image: string | null;
  audio?: string | null;
}

interface StorybookReaderProps {
  childName: string;
  storyText: string;
  pages: PageContent[];
  fullAudioUrl: string | null;
  onDownloadPdf: () => void;
  onDownloadAudio?: () => void;
}

export function StorybookReader({
  childName,
  pages,
  fullAudioUrl,
  onDownloadPdf,
  onDownloadAudio,
}: StorybookReaderProps) {
  const [currentPageIndex, setCurrentPageIndex] = useState(0);
  const [isAnimating, setIsAnimating] = useState(false);
  const contentRef = useRef<HTMLDivElement>(null);
  const currentPage = pages[currentPageIndex];

  const changePage = useCallback(
    (newIndex: number) => {
      if (newIndex < 0 || newIndex >= pages.length || isAnimating) return;
      setIsAnimating(true);
      setTimeout(() => {
        setCurrentPageIndex(newIndex);
        setIsAnimating(false);
      }, 300);
    },
    [pages.length, isAnimating],
  );

  const goToNextPage = () => changePage(currentPageIndex + 1);
  const goToPreviousPage = () => changePage(currentPageIndex - 1);

  // Split text into words for the animated reveal
  const words = currentPage.text.split(" ");

  return (
    <section
      style={{
        minHeight: "100vh",
        background:
          "linear-gradient(160deg, #fdf6ec 0%, #fce8d5 40%, #f0e6f6 100%)",
        padding: "48px 16px",
        fontFamily: "'Georgia', 'Times New Roman', serif",
      }}
    >
      {/* Decorative corner stars */}
      <style>{`
        @keyframes fadeSlideIn {
          from { opacity: 0; transform: translateY(12px); }
          to   { opacity: 1; transform: translateY(0); }
        }
        @keyframes wordReveal {
          from { opacity: 0; transform: translateY(6px) scale(0.97); }
          to   { opacity: 1; transform: translateY(0) scale(1); }
        }
        @keyframes pageFlip {
          0%   { opacity: 1; transform: rotateY(0deg); }
          50%  { opacity: 0; transform: rotateY(8deg) scale(0.97); }
          100% { opacity: 1; transform: rotateY(0deg); }
        }
        @keyframes floatStar {
          0%, 100% { transform: translateY(0px) rotate(0deg); }
          50%       { transform: translateY(-8px) rotate(15deg); }
        }
        .page-content {
          animation: fadeSlideIn 0.4s ease both;
        }
        .page-content.animating {
          animation: pageFlip 0.35s ease both;
        }
        .story-word {
          display: inline-block;
          animation: wordReveal 0.4s ease both;
        }
        .nav-btn {
          transition: all 0.2s ease;
          cursor: pointer;
        }
        .nav-btn:hover:not(:disabled) {
          transform: scale(1.05);
        }
        .nav-btn:disabled {
          opacity: 0.35;
          cursor: not-allowed;
        }
        .page-dot {
          transition: all 0.25s ease;
          cursor: pointer;
          border: none;
          padding: 0;
        }
        .page-dot:hover { transform: scale(1.3); }
        .floating-star {
          position: absolute;
          animation: floatStar 3s ease-in-out infinite;
          pointer-events: none;
          user-select: none;
        }
        .download-btn {
          transition: all 0.2s ease;
        }
        .download-btn:hover {
          transform: translateY(-2px);
          box-shadow: 0 8px 24px rgba(0,0,0,0.15);
        }
      `}</style>

      <div style={{ maxWidth: "900px", margin: "0 auto" }}>
        {/* Header */}
        <div
          style={{
            textAlign: "center",
            marginBottom: "40px",
            position: "relative",
          }}
        >
          <span
            className="floating-star"
            style={{
              left: "8%",
              top: "-10px",
              fontSize: "22px",
              animationDelay: "0s",
            }}
          >
            ⭐
          </span>
          <span
            className="floating-star"
            style={{
              right: "10%",
              top: "0px",
              fontSize: "16px",
              animationDelay: "1.2s",
            }}
          >
            ✨
          </span>
          <span
            className="floating-star"
            style={{
              left: "22%",
              top: "20px",
              fontSize: "12px",
              animationDelay: "2s",
            }}
          >
            🌟
          </span>

          <h1
            style={{
              fontSize: "clamp(1.8rem, 5vw, 3rem)",
              fontWeight: "800",
              color: "#3a2a5e",
              marginBottom: "8px",
              letterSpacing: "-0.02em",
              textShadow: "2px 2px 0px rgba(255,200,100,0.4)",
            }}
          >
            ✨ {childName}'s Magical Story ✨
          </h1>
          <p
            style={{ color: "#7a6a9e", fontSize: "1rem", fontStyle: "italic" }}
          >
            A personalized adventure created just for you
          </p>
        </div>

        {/* Book */}
        <div
          style={{
            background: "white",
            borderRadius: "24px",
            boxShadow:
              "0 20px 60px rgba(100,60,180,0.12), 0 4px 16px rgba(0,0,0,0.08)",
            border: "1px solid rgba(200,180,240,0.4)",
            overflow: "hidden",
            marginBottom: "28px",
          }}
        >
          {/* Book spine accent */}
          <div
            style={{
              height: "6px",
              background:
                "linear-gradient(90deg, #c084fc, #f59e0b, #34d399, #60a5fa)",
            }}
          />

          <div style={{ padding: "clamp(20px, 4vw, 40px)" }}>
            {/* Page spread */}
            <div
              ref={contentRef}
              className={`page-content ${isAnimating ? "animating" : ""}`}
              style={{
                display: "grid",
                gridTemplateColumns: "1fr 1fr",
                gap: "32px",
                minHeight: "380px",
                marginBottom: "28px",
              }}
            >
              {/* Left — Text */}
              <div
                style={{
                  display: "flex",
                  flexDirection: "column",
                  justifyContent: "space-between",
                  padding: "24px",
                  background:
                    "linear-gradient(135deg, #fdfbf7 0%, #fef9f0 100%)",
                  borderRadius: "16px",
                  border: "1px solid rgba(245,200,100,0.3)",
                }}
              >
                <div>
                  {/* Decorative quote mark */}
                  <div
                    style={{
                      fontSize: "64px",
                      lineHeight: "0.6",
                      color: "#f59e0b",
                      opacity: 0.3,
                      marginBottom: "12px",
                      fontFamily: "Georgia, serif",
                    }}
                  >
                    "
                  </div>

                  <p
                    style={{
                      fontSize: "clamp(1rem, 2vw, 1.2rem)",
                      lineHeight: "1.85",
                      color: "#2d1f4e",
                      margin: 0,
                    }}
                  >
                    {words.map((word, i) => (
                      <span
                        key={`${currentPageIndex}-${i}`}
                        className="story-word"
                        style={{
                          animationDelay: `${i * 0.035}s`,
                          marginRight: "0.28em",
                        }}
                      >
                        {word}
                      </span>
                    ))}
                  </p>
                </div>

                <div
                  style={{
                    marginTop: "20px",
                    paddingTop: "12px",
                    borderTop: "1px dashed rgba(200,160,80,0.3)",
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "center",
                  }}
                >
                  <span
                    style={{
                      fontSize: "0.8rem",
                      color: "#a08060",
                      fontStyle: "italic",
                    }}
                  >
                    Page {currentPageIndex + 1} of {pages.length}
                  </span>
                  <span style={{ fontSize: "18px" }}>📖</span>
                </div>
              </div>

              {/* Right — Illustration */}
              <div
                style={{
                  borderRadius: "16px",
                  overflow: "hidden",
                  background:
                    "linear-gradient(135deg, #f0e6ff 0%, #fce8d5 50%, #d4f1e8 100%)",
                  border: "2px solid rgba(192,132,252,0.25)",
                  minHeight: "320px",
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                  position: "relative",
                }}
              >
                {currentPage.image ? (
                  <img
                    src={currentPage.image}
                    alt={`Illustration for page ${currentPageIndex + 1}`}
                    style={{
                      width: "100%",
                      height: "100%",
                      objectFit: "cover",
                    }}
                  />
                ) : (
                  <div style={{ textAlign: "center", padding: "32px" }}>
                    <div style={{ fontSize: "64px", marginBottom: "12px" }}>
                      🎨
                    </div>
                    <p
                      style={{
                        color: "#9070b0",
                        fontStyle: "italic",
                        fontSize: "0.9rem",
                      }}
                    >
                      Beautiful AI illustration
                    </p>
                    <p
                      style={{
                        color: "#b090c8",
                        fontSize: "0.75rem",
                        marginTop: "6px",
                      }}
                    >
                      Page {currentPageIndex + 1}
                    </p>
                  </div>
                )}

                {/* Page number badge */}
                <div
                  style={{
                    position: "absolute",
                    bottom: "12px",
                    right: "12px",
                    background: "rgba(255,255,255,0.85)",
                    backdropFilter: "blur(4px)",
                    borderRadius: "20px",
                    padding: "4px 10px",
                    fontSize: "0.75rem",
                    color: "#6040a0",
                    fontWeight: "600",
                    border: "1px solid rgba(192,132,252,0.3)",
                  }}
                >
                  {currentPageIndex + 1} / {pages.length}
                </div>
              </div>
            </div>

            {/* Navigation */}
            <div
              style={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                marginBottom: "24px",
              }}
            >
              <button
                className="nav-btn"
                onClick={goToPreviousPage}
                disabled={currentPageIndex === 0}
                style={{
                  background:
                    currentPageIndex === 0
                      ? "#f3f0f9"
                      : "linear-gradient(135deg, #7c3aed, #9d4bea)",
                  color: currentPageIndex === 0 ? "#bbb" : "white",
                  border: "none",
                  borderRadius: "50px",
                  padding: "10px 24px",
                  fontSize: "0.9rem",
                  fontWeight: "600",
                  fontFamily: "inherit",
                  display: "flex",
                  alignItems: "center",
                  gap: "6px",
                }}
              >
                ← Previous
              </button>

              {/* Dot indicators */}
              <div
                style={{ display: "flex", gap: "8px", alignItems: "center" }}
              >
                {pages.map((_, index) => (
                  <button
                    key={index}
                    className="page-dot"
                    onClick={() => changePage(index)}
                    style={{
                      width: index === currentPageIndex ? "28px" : "10px",
                      height: "10px",
                      borderRadius: "5px",
                      background:
                        index === currentPageIndex
                          ? "linear-gradient(90deg, #7c3aed, #f59e0b)"
                          : "rgba(150,120,200,0.3)",
                    }}
                    aria-label={`Go to page ${index + 1}`}
                  />
                ))}
              </div>

              <button
                className="nav-btn"
                onClick={goToNextPage}
                disabled={currentPageIndex === pages.length - 1}
                style={{
                  background:
                    currentPageIndex === pages.length - 1
                      ? "#f3f0f9"
                      : "linear-gradient(135deg, #7c3aed, #9d4bea)",
                  color:
                    currentPageIndex === pages.length - 1 ? "#bbb" : "white",
                  border: "none",
                  borderRadius: "50px",
                  padding: "10px 24px",
                  fontSize: "0.9rem",
                  fontWeight: "600",
                  fontFamily: "inherit",
                  display: "flex",
                  alignItems: "center",
                  gap: "6px",
                }}
              >
                Next →
              </button>
            </div>

            {/* Audio Player */}
            <AudioPlayer
              pageAudioUrl={currentPage.audio ?? null}
              fullAudioUrl={fullAudioUrl ?? null}
              pageIndex={currentPageIndex}
            />
          </div>
        </div>

        {/* Download buttons */}
        <div
          style={{
            display: "flex",
            gap: "16px",
            justifyContent: "center",
            flexWrap: "wrap",
          }}
        >
          <button
            className="download-btn"
            onClick={onDownloadPdf}
            style={{
              background: "linear-gradient(135deg, #7c3aed 0%, #a855f7 100%)",
              color: "white",
              border: "none",
              borderRadius: "50px",
              padding: "16px 32px",
              fontSize: "1rem",
              fontWeight: "700",
              fontFamily: "inherit",
              cursor: "pointer",
              display: "flex",
              alignItems: "center",
              gap: "8px",
              boxShadow: "0 4px 20px rgba(124,58,237,0.35)",
            }}
          >
            <span style={{ fontSize: "1.2rem" }}>📥</span> Download as PDF
          </button>

          {(fullAudioUrl || pages.some((p) => p.audio)) && onDownloadAudio && (
            <button
              className="download-btn"
              onClick={onDownloadAudio}
              style={{
                background: "linear-gradient(135deg, #f59e0b 0%, #f97316 100%)",
                color: "white",
                border: "none",
                borderRadius: "50px",
                padding: "16px 32px",
                fontSize: "1rem",
                fontWeight: "700",
                fontFamily: "inherit",
                cursor: "pointer",
                display: "flex",
                alignItems: "center",
                gap: "8px",
                boxShadow: "0 4px 20px rgba(245,158,11,0.35)",
              }}
            >
              <span style={{ fontSize: "1.2rem" }}>🎙️</span> Download Narration
            </button>
          )}
        </div>

        <p
          style={{
            textAlign: "center",
            color: "#9080b0",
            fontSize: "0.8rem",
            marginTop: "16px",
            fontStyle: "italic",
          }}
        >
          Save your story as a beautiful PDF or audio to keep forever
        </p>
      </div>
    </section>
  );
}

"use client";

import { useState, useRef } from "react";
import Image from "next/image";

interface StoryForm {
  childName: string;
  targetAge: string;
  storyPrompt: string;
  childPhoto: string | null;
}

interface CreationFormProps {
  onSubmit: (formData: StoryForm) => void;
  isLoading?: boolean;
}

export function CreationForm({
  onSubmit,
  isLoading = false,
}: CreationFormProps) {
  const [form, setForm] = useState<StoryForm>({
    childName: "",
    targetAge: "",
    storyPrompt: "",
    childPhoto: null,
  });
  const [photoPreview, setPhotoPreview] = useState<string | null>(null);
  const [dragOver, setDragOver] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleFile = (file: File) => {
    const reader = new FileReader();
    reader.onloadend = () => {
      const result = reader.result as string;
      setPhotoPreview(result);
      setForm((p) => ({ ...p, childPhoto: result }));
    };
    reader.readAsDataURL(file);
  };

  const handleImageUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) handleFile(file);
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setDragOver(false);
    const file = e.dataTransfer.files?.[0];
    if (file && file.type.startsWith("image/")) handleFile(file);
  };

  const handleChange = (field: keyof StoryForm, value: string) =>
    setForm((p) => ({ ...p, [field]: value }));

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (form.childName && form.targetAge && form.storyPrompt) onSubmit(form);
  };

  const isValid = form.childName && form.targetAge && form.storyPrompt;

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
        @import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@700;900&family=Lato:wght@300;400;700&display=swap');

        @keyframes floatStar {
          0%, 100% { transform: translateY(0) rotate(0deg); }
          50%       { transform: translateY(-10px) rotate(12deg); }
        }
        @keyframes fadeUp {
          from { opacity: 0; transform: translateY(18px); }
          to   { opacity: 1; transform: translateY(0); }
        }

        .cf-float-a { position: absolute; animation: floatStar 4s ease-in-out infinite; pointer-events: none; }
        .cf-float-b { position: absolute; animation: floatStar 5.5s ease-in-out infinite; animation-delay:1s; pointer-events: none; }
        .cf-float-c { position: absolute; animation: floatStar 3.8s ease-in-out infinite; animation-delay:2s; pointer-events: none; }

        .cf-card {
          background: white;
          border-radius: 24px;
          box-shadow: 0 16px 48px rgba(100,60,180,0.1), 0 4px 16px rgba(0,0,0,0.06);
          border: 1px solid rgba(200,180,240,0.4);
          overflow: hidden;
          margin-bottom: 20px;
          animation: fadeUp 0.5s ease both;
        }
        .cf-card-stripe { height: 4px; background: linear-gradient(90deg,#c084fc,#f59e0b,#34d399,#60a5fa); }
        .cf-card-body   { padding: 32px; }
        .cf-card-title  {
          display: flex; align-items: center; gap: 12px;
          margin-bottom: 20px;
          font-family: 'Playfair Display', Georgia, serif;
          font-size: 1.25rem; font-weight: 700; color: #2d1f4e;
        }
        .cf-icon-badge {
          width: 40px; height: 40px; border-radius: 12px;
          background: rgba(124,58,237,0.1);
          border: 1.5px solid rgba(124,58,237,0.2);
          display: flex; align-items: center; justify-content: center; font-size: 20px;
          flex-shrink: 0;
        }

        .cf-label {
          display: block;
          font-size: 0.88rem; font-weight: 700; color: #2d1f4e;
          font-family: 'Lato', sans-serif; letter-spacing: 0.04em;
          text-transform: uppercase; margin-bottom: 8px;
        }

        .cf-input {
          width: 100%; box-sizing: border-box;
          padding: 12px 16px;
          border-radius: 14px;
          border: 1.5px solid rgba(200,180,240,0.5);
          background: #fdfbf7;
          font-size: 0.95rem; color: #2d1f4e;
          font-family: 'Lato', Georgia, sans-serif;
          outline: none;
          transition: border-color 0.2s, box-shadow 0.2s;
        }
        .cf-input:focus {
          border-color: rgba(124,58,237,0.5);
          box-shadow: 0 0 0 3px rgba(124,58,237,0.08);
        }
        .cf-input::placeholder { color: #b0a0c8; }

        .cf-select {
          width: 100%; box-sizing: border-box;
          padding: 12px 16px;
          border-radius: 14px;
          border: 1.5px solid rgba(200,180,240,0.5);
          background: #fdfbf7;
          font-size: 0.95rem; color: #2d1f4e;
          font-family: 'Lato', Georgia, sans-serif;
          outline: none; cursor: pointer;
          appearance: none;
          background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='8' viewBox='0 0 12 8'%3E%3Cpath d='M1 1l5 5 5-5' stroke='%239080b0' stroke-width='1.5' fill='none' stroke-linecap='round'/%3E%3C/svg%3E");
          background-repeat: no-repeat;
          background-position: right 14px center;
          transition: border-color 0.2s, box-shadow 0.2s;
        }
        .cf-select:focus {
          border-color: rgba(124,58,237,0.5);
          box-shadow: 0 0 0 3px rgba(124,58,237,0.08);
        }

        .cf-textarea {
          width: 100%; box-sizing: border-box;
          padding: 14px 16px; resize: none;
          border-radius: 14px;
          border: 1.5px solid rgba(200,180,240,0.5);
          background: #fdfbf7;
          font-size: 0.95rem; color: #2d1f4e; line-height: 1.7;
          font-family: 'Lato', Georgia, sans-serif;
          outline: none;
          transition: border-color 0.2s, box-shadow 0.2s;
        }
        .cf-textarea:focus {
          border-color: rgba(124,58,237,0.5);
          box-shadow: 0 0 0 3px rgba(124,58,237,0.08);
        }
        .cf-textarea::placeholder { color: #b0a0c8; }

        .cf-upload-zone {
          border: 2px dashed rgba(192,132,252,0.45);
          border-radius: 18px;
          padding: 36px 24px;
          cursor: pointer; text-align: center;
          transition: all 0.25s ease;
          background: rgba(240,230,255,0.15);
        }
        .cf-upload-zone:hover, .cf-upload-zone.drag-over {
          border-color: rgba(124,58,237,0.65);
          background: rgba(124,58,237,0.04);
          transform: translateY(-1px);
        }

        .cf-submit-btn {
          width: 100%;
          background: linear-gradient(135deg, #7c3aed 0%, #a855f7 100%);
          color: white; border: none; border-radius: 50px;
          padding: 18px 36px;
          font-size: 1.05rem; font-weight: 700;
          font-family: 'Lato', sans-serif; letter-spacing: 0.01em;
          cursor: pointer;
          box-shadow: 0 8px 28px rgba(124,58,237,0.35);
          transition: all 0.25s ease;
          position: relative; overflow: hidden;
        }
        .cf-submit-btn::before {
          content: '';
          position: absolute; inset: 0;
          background: linear-gradient(135deg, rgba(255,255,255,0.12), transparent);
          border-radius: 50px;
        }
        .cf-submit-btn:hover:not(:disabled) {
          transform: translateY(-2px);
          box-shadow: 0 14px 36px rgba(124,58,237,0.45);
        }
        .cf-submit-btn:disabled {
          opacity: 0.4; cursor: not-allowed; box-shadow: none; transform: none;
        }

        @keyframes spinStar { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }
        .spin-star { display: inline-block; animation: spinStar 1s linear infinite; margin-right: 8px; }

        .age-grid {
          display: grid;
          grid-template-columns: repeat(4, 1fr);
          gap: 10px;
        }
        @media (max-width: 600px) { .age-grid { grid-template-columns: repeat(2, 1fr); } }

        .age-pill {
          border-radius: 50px;
          padding: 10px 4px;
          border: 1.5px solid rgba(200,180,240,0.5);
          background: #fdfbf7;
          font-size: 0.82rem; font-weight: 700;
          font-family: 'Lato', sans-serif; color: #7060a0;
          cursor: pointer; text-align: center;
          transition: all 0.2s ease;
        }
        .age-pill:hover { border-color: rgba(124,58,237,0.5); color: #7c3aed; background: rgba(124,58,237,0.04); }
        .age-pill.selected {
          background: linear-gradient(135deg, #7c3aed, #a855f7);
          color: white; border-color: transparent;
          box-shadow: 0 4px 14px rgba(124,58,237,0.3);
        }
      `}</style>

      {/* Floating accent marks */}
      <div
        className="cf-float-a"
        style={{
          top: "6%",
          left: "4%",
          fontSize: "24px",
          color: "#f59e0b",
          opacity: 0.7,
        }}
      >
        ✦
      </div>
      <div
        className="cf-float-b"
        style={{
          top: "10%",
          right: "5%",
          fontSize: "16px",
          color: "#a855f7",
          opacity: 0.6,
        }}
      >
        ◆
      </div>
      <div
        className="cf-float-c"
        style={{
          bottom: "8%",
          right: "8%",
          fontSize: "20px",
          color: "#f59e0b",
          opacity: 0.5,
        }}
      >
        ✦
      </div>
      <div
        className="cf-float-a"
        style={{
          bottom: "14%",
          left: "6%",
          fontSize: "12px",
          color: "#7c3aed",
          opacity: 0.45,
          animationDelay: "1.5s",
        }}
      >
        ◆
      </div>

      {/* Background blobs */}
      <div
        style={{
          position: "absolute",
          top: "-60px",
          right: "-60px",
          width: "280px",
          height: "280px",
          borderRadius: "50%",
          background:
            "radial-gradient(circle,rgba(192,132,252,0.14) 0%,transparent 70%)",
          pointerEvents: "none",
        }}
      />
      <div
        style={{
          position: "absolute",
          bottom: "-40px",
          left: "-60px",
          width: "260px",
          height: "260px",
          borderRadius: "50%",
          background:
            "radial-gradient(circle,rgba(245,158,11,0.1) 0%,transparent 70%)",
          pointerEvents: "none",
        }}
      />

      <div
        style={{
          maxWidth: "680px",
          margin: "0 auto",
          position: "relative",
          zIndex: 10,
        }}
      >
        {/* Header */}
        <div style={{ textAlign: "center", marginBottom: "40px" }}>
          <h2
            style={{
              fontSize: "clamp(1.9rem,5vw,2.8rem)",
              fontWeight: "900",
              fontFamily: "'Playfair Display', Georgia, serif",
              color: "#2d1f4e",
              letterSpacing: "-0.02em",
              marginBottom: "10px",
            }}
          >
            Create a Magical Story
          </h2>
          <p
            style={{
              fontSize: "1rem",
              color: "#7a6a9e",
              fontFamily: "'Lato',sans-serif",
              fontWeight: "300",
              lineHeight: "1.6",
            }}
          >
            Fill in the details and let AI craft a personalised adventure
          </p>
          <div
            style={{
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              gap: "10px",
              marginTop: "14px",
            }}
          >
            <div
              style={{
                height: "1px",
                width: "50px",
                background: "linear-gradient(90deg,transparent,#c084fc)",
              }}
            />
            <span style={{ color: "#f59e0b", fontSize: "16px" }}>◆</span>
            <div
              style={{
                height: "1px",
                width: "50px",
                background: "linear-gradient(90deg,#c084fc,transparent)",
              }}
            />
          </div>
        </div>

        <form onSubmit={handleSubmit}>
          {/* ── Card 1: The Hero ── */}
          <div className="cf-card" style={{ animationDelay: "0.1s" }}>
            <div className="cf-card-stripe" />
            <div className="cf-card-body">
              <div className="cf-card-title">
                <div className="cf-icon-badge">📸</div>
                The Hero
              </div>
              <p
                style={{
                  fontSize: "0.88rem",
                  color: "#9080b0",
                  fontFamily: "'Lato',sans-serif",
                  fontWeight: "300",
                  marginBottom: "20px",
                  lineHeight: "1.6",
                }}
              >
                Upload a photo of your child — we'll weave them into every
                illustration.
              </p>

              <div style={{ display: "flex", gap: "20px", flexWrap: "wrap" }}>
                {/* Upload zone */}
                <div
                  className={`cf-upload-zone${dragOver ? " drag-over" : ""}`}
                  style={{ flex: "1 1 220px" }}
                  onClick={() => fileInputRef.current?.click()}
                  onDragOver={(e) => {
                    e.preventDefault();
                    setDragOver(true);
                  }}
                  onDragLeave={() => setDragOver(false)}
                  onDrop={handleDrop}
                >
                  <input
                    ref={fileInputRef}
                    type="file"
                    accept="image/*"
                    onChange={handleImageUpload}
                    style={{ display: "none" }}
                  />
                  {!photoPreview ? (
                    <>
                      <div style={{ fontSize: "36px", marginBottom: "10px" }}>
                        ✦
                      </div>
                      <p
                        style={{
                          fontWeight: "700",
                          color: "#2d1f4e",
                          fontSize: "0.9rem",
                          marginBottom: "4px",
                          fontFamily: "'Lato',sans-serif",
                        }}
                      >
                        Click or drag to upload
                      </p>
                      <p
                        style={{
                          fontSize: "0.78rem",
                          color: "#a090c0",
                          fontFamily: "'Lato',sans-serif",
                        }}
                      >
                        PNG, JPG, GIF · up to 10 MB
                      </p>
                    </>
                  ) : (
                    <>
                      <div
                        style={{
                          fontSize: "28px",
                          marginBottom: "8px",
                          color: "#34d399",
                        }}
                      >
                        ✓
                      </div>
                      <p
                        style={{
                          fontWeight: "700",
                          color: "#2d1f4e",
                          fontSize: "0.9rem",
                          fontFamily: "'Lato',sans-serif",
                        }}
                      >
                        Photo ready!
                      </p>
                      <p
                        style={{
                          fontSize: "0.75rem",
                          color: "#a090c0",
                          fontFamily: "'Lato',sans-serif",
                        }}
                      >
                        Click to change
                      </p>
                    </>
                  )}
                </div>

                {/* Preview */}
                {photoPreview && (
                  <div
                    style={{
                      flex: "1 1 180px",
                      borderRadius: "16px",
                      overflow: "hidden",
                      border: "2px solid rgba(192,132,252,0.3)",
                      boxShadow: "0 8px 24px rgba(100,60,180,0.1)",
                      position: "relative",
                      aspectRatio: "1",
                      maxHeight: "200px",
                    }}
                  >
                    <Image
                      src={photoPreview}
                      alt="Child preview"
                      fill
                      style={{ objectFit: "cover" }}
                    />
                  </div>
                )}
              </div>
            </div>
          </div>

          {/* ── Card 2: The Adventure ── */}
          <div className="cf-card" style={{ animationDelay: "0.2s" }}>
            <div className="cf-card-stripe" />
            <div className="cf-card-body">
              <div className="cf-card-title">
                <div className="cf-icon-badge">🚀</div>
                The Adventure
              </div>

              {/* Hero name */}
              <div style={{ marginBottom: "20px" }}>
                <label className="cf-label">Hero's Name</label>
                <input
                  type="text"
                  placeholder="e.g., Emma"
                  value={form.childName}
                  onChange={(e) => handleChange("childName", e.target.value)}
                  className="cf-input"
                />
              </div>

              {/* Age pills */}
              <div style={{ marginBottom: "20px" }}>
                <label className="cf-label">Target Age</label>
                <div className="age-grid">
                  {[
                    { label: "3–5 yrs", value: "3-5" },
                    { label: "6–8 yrs", value: "6-8" },
                    { label: "9–12 yrs", value: "9-12" },
                    { label: "13+ yrs", value: "13+" },
                  ].map((opt) => (
                    <button
                      key={opt.value}
                      type="button"
                      className={`age-pill${form.targetAge === opt.value ? " selected" : ""}`}
                      onClick={() => handleChange("targetAge", opt.value)}
                    >
                      {opt.label}
                    </button>
                  ))}
                </div>
              </div>

              {/* Story prompt */}
              <div>
                <label className="cf-label">
                  What should the story be about?
                </label>
                <textarea
                  rows={5}
                  placeholder="e.g., A space adventure where Emma discovers a new planet full of friendly aliens, or a magical forest where Emma finds a hidden kingdom of talking animals..."
                  value={form.storyPrompt}
                  onChange={(e) => handleChange("storyPrompt", e.target.value)}
                  className="cf-textarea"
                />
                <p
                  style={{
                    fontSize: "0.78rem",
                    color: "#a090c0",
                    marginTop: "6px",
                    fontFamily: "'Lato',sans-serif",
                  }}
                >
                  The more details you give, the richer the story becomes.
                </p>
              </div>
            </div>
          </div>

          {/* ── Submit ── */}
          <button
            type="submit"
            disabled={!isValid || isLoading}
            className="cf-submit-btn"
          >
            {isLoading ? (
              <>
                <span className="spin-star">✦</span>Creating Magic...
              </>
            ) : (
              "Generate Story"
            )}
          </button>

          {!isValid && (
            <p
              style={{
                textAlign: "center",
                fontSize: "0.8rem",
                color: "#a090c0",
                marginTop: "10px",
                fontFamily: "'Lato',sans-serif",
                fontStyle: "italic",
              }}
            >
              Fill in all fields above to continue
            </p>
          )}
        </form>
      </div>
    </section>
  );
}

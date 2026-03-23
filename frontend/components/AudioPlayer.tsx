"use client";

import { useState, useEffect, useRef } from "react";

interface AudioPlayerProps {
  /** Audio URL for the current page (from backend) */
  pageAudioUrl: string | null;
  /** Full story narration URL */
  fullAudioUrl: string | null;
  /** Current page index (used to reset player on page change) */
  pageIndex: number;
}

export function AudioPlayer({
  pageAudioUrl,
  fullAudioUrl,
  pageIndex,
}: AudioPlayerProps) {
  const [mode, setMode] = useState<"page" | "full">("page");
  const [isPlaying, setIsPlaying] = useState(false);
  const [progress, setProgress] = useState(0);
  const [currentTime, setCurrentTime] = useState(0);
  const [duration, setDuration] = useState(0);
  const [isLoading, setIsLoading] = useState(false);
  const audioRef = useRef<HTMLAudioElement>(null);

  const activeUrl = mode === "full" ? fullAudioUrl : pageAudioUrl;
  const hasAudio = !!activeUrl;

  // When page changes or mode changes — reset state
  useEffect(() => {
    if (audioRef.current) {
      audioRef.current.pause();
      audioRef.current.currentTime = 0;
    }
    setIsPlaying(false);
    setProgress(0);
    setCurrentTime(0);
    setDuration(0);
  }, [pageIndex, mode]);

  // Update audio src when activeUrl changes
  useEffect(() => {
    if (audioRef.current && activeUrl) {
      audioRef.current.src = activeUrl;
      audioRef.current.load();
    }
  }, [activeUrl]);

  const handlePlayPause = async () => {
    if (!audioRef.current || !hasAudio) return;
    if (isPlaying) {
      audioRef.current.pause();
      setIsPlaying(false);
    } else {
      setIsLoading(true);
      try {
        await audioRef.current.play();
        setIsPlaying(true);
      } catch (e) {
        console.error("Audio play failed:", e);
      } finally {
        setIsLoading(false);
      }
    }
  };

  const handleTimeUpdate = () => {
    if (!audioRef.current) return;
    const cur = audioRef.current.currentTime;
    const dur = audioRef.current.duration || 0;
    setCurrentTime(cur);
    setDuration(dur);
    setProgress(dur > 0 ? (cur / dur) * 100 : 0);
  };

  const handleLoadedMetadata = () => {
    if (audioRef.current) setDuration(audioRef.current.duration);
  };

  const handleProgressClick = (e: React.MouseEvent<HTMLDivElement>) => {
    if (!audioRef.current || !hasAudio) return;
    const rect = e.currentTarget.getBoundingClientRect();
    const pct = (e.clientX - rect.left) / rect.width;
    audioRef.current.currentTime = pct * (audioRef.current.duration || 0);
  };

  const handleEnded = () => {
    setIsPlaying(false);
    setProgress(0);
    if (audioRef.current) audioRef.current.currentTime = 0;
  };

  const formatTime = (t: number) => {
    if (!t || isNaN(t)) return "0:00";
    const m = Math.floor(t / 60);
    const s = Math.floor(t % 60);
    return `${m}:${s.toString().padStart(2, "0")}`;
  };

  // Animated waveform bars
  const BAR_COUNT = 32;

  return (
    <div
      style={{
        background:
          "linear-gradient(135deg, rgba(124,58,237,0.08) 0%, rgba(245,158,11,0.06) 100%)",
        borderRadius: "16px",
        padding: "20px 24px",
        border: "1px solid rgba(124,58,237,0.15)",
      }}
    >
      <style>{`
        @keyframes barDance {
          0%, 100% { height: 30%; }
          50%       { height: 80%; }
        }
        .wavebar-active {
          animation: barDance var(--dur, 0.6s) ease-in-out infinite;
        }
        .progress-track {
          cursor: pointer;
          transition: height 0.15s;
        }
        .progress-track:hover { height: 8px !important; }
      `}</style>

      {/* Header row */}
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          marginBottom: "16px",
        }}
      >
        <div>
          <h3
            style={{
              fontWeight: "700",
              color: "#3a2a5e",
              margin: 0,
              fontSize: "0.95rem",
              display: "flex",
              alignItems: "center",
              gap: "6px",
            }}
          >
            <span style={{ fontSize: "1.2rem" }}>🎙️</span> AI Narration
          </h3>
          <p
            style={{
              fontSize: "0.75rem",
              color: "#9080b0",
              margin: "2px 0 0",
              fontStyle: "italic",
            }}
          >
            {hasAudio
              ? "Listen to this page being read aloud"
              : "Audio not available for this page"}
          </p>
        </div>

        {/* Mode toggle — only show if full audio also exists */}
        {fullAudioUrl && pageAudioUrl && (
          <div
            style={{
              display: "flex",
              background: "rgba(124,58,237,0.1)",
              borderRadius: "20px",
              padding: "3px",
              gap: "2px",
            }}
          >
            {(["page", "full"] as const).map((m) => (
              <button
                key={m}
                onClick={() => setMode(m)}
                style={{
                  background:
                    mode === m
                      ? "linear-gradient(135deg,#7c3aed,#a855f7)"
                      : "transparent",
                  color: mode === m ? "white" : "#7c3aed",
                  border: "none",
                  borderRadius: "16px",
                  padding: "4px 12px",
                  fontSize: "0.72rem",
                  fontWeight: "600",
                  cursor: "pointer",
                  transition: "all 0.2s",
                  fontFamily: "inherit",
                }}
              >
                {m === "page" ? "This Page" : "Full Story"}
              </button>
            ))}
          </div>
        )}
      </div>

      {/* Player */}
      <div style={{ display: "flex", alignItems: "center", gap: "14px" }}>
        {/* Play/Pause button */}
        <button
          onClick={handlePlayPause}
          disabled={!hasAudio || isLoading}
          style={{
            width: "48px",
            height: "48px",
            borderRadius: "50%",
            background: !hasAudio
              ? "#e8e4f0"
              : isPlaying
                ? "linear-gradient(135deg,#7c3aed,#a855f7)"
                : "linear-gradient(135deg,rgba(124,58,237,0.15),rgba(168,85,247,0.15))",
            border: "2px solid rgba(124,58,237,0.25)",
            color: !hasAudio ? "#bbb" : isPlaying ? "white" : "#7c3aed",
            fontSize: "1.2rem",
            cursor: hasAudio ? "pointer" : "not-allowed",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            transition: "all 0.2s",
            flexShrink: 0,
          }}
          aria-label={isPlaying ? "Pause" : "Play"}
        >
          {isLoading ? "⏳" : isPlaying ? "⏸" : "▶"}
        </button>

        <div style={{ flex: 1, minWidth: 0 }}>
          {/* Waveform visualization */}
          <div
            style={{
              display: "flex",
              alignItems: "center",
              gap: "2px",
              height: "40px",
              marginBottom: "8px",
            }}
          >
            {Array.from({ length: BAR_COUNT }).map((_, i) => {
              const isFilled = hasAudio && i / BAR_COUNT <= progress / 100;
              const seed = ((i * 137 + 42) % 71) / 71;
              const naturalHeight = 20 + seed * 60;
              return (
                <div
                  key={i}
                  className={isPlaying ? "wavebar-active" : ""}
                  style={{
                    flex: 1,
                    borderRadius: "2px",
                    background: isFilled
                      ? "linear-gradient(to top, #7c3aed, #c084fc)"
                      : "rgba(192,132,252,0.2)",
                    height: `${naturalHeight}%`,
                    transition: "background 0.15s",
                    ["--dur" as string]: `${0.4 + seed * 0.5}s`,
                    animationDelay: `${seed * 0.3}s`,
                  }}
                />
              );
            })}
          </div>

          {/* Progress bar */}
          <div
            className="progress-track"
            onClick={handleProgressClick}
            style={{
              height: "5px",
              background: "rgba(192,132,252,0.2)",
              borderRadius: "3px",
              position: "relative",
              cursor: hasAudio ? "pointer" : "default",
            }}
          >
            <div
              style={{
                height: "100%",
                width: `${progress}%`,
                background: "linear-gradient(90deg, #7c3aed, #f59e0b)",
                borderRadius: "3px",
                transition: "width 0.1s linear",
              }}
            />
          </div>

          {/* Time */}
          <div
            style={{
              display: "flex",
              justifyContent: "space-between",
              fontSize: "0.7rem",
              color: "#9080b0",
              marginTop: "4px",
            }}
          >
            <span>{formatTime(currentTime)}</span>
            <span>{formatTime(duration)}</span>
          </div>
        </div>
      </div>

      <p
        style={{
          textAlign: "center",
          fontSize: "0.7rem",
          color: "#b0a0c8",
          marginTop: "10px",
          marginBottom: 0,
          fontStyle: "italic",
        }}
      >
        {hasAudio
          ? "Narrated by Qwen3-TTS • High Quality Audio"
          : "Generate your story to hear the narration"}
      </p>

      {/* Hidden audio element */}
      <audio
        ref={audioRef}
        onTimeUpdate={handleTimeUpdate}
        onLoadedMetadata={handleLoadedMetadata}
        onEnded={handleEnded}
        onPause={() => setIsPlaying(false)}
        onPlay={() => setIsPlaying(true)}
      />
    </div>
  );
}

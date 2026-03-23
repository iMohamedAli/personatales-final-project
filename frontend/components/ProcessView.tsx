"use client";

import { useEffect, useState } from "react";
import { Stepper } from "@/components/Stepper";

type StepStatus = "pending" | "processing" | "completed" | "failed";

interface Step {
  id: string;
  label: string;
  description: string;
  status: StepStatus;
  icon: string;
}

interface ProcessViewProps {
  jobId: string | null;
  childName: string;
  onComplete: (story: any) => void;
}

export function ProcessView({
  jobId,
  childName,
  onComplete,
}: ProcessViewProps) {
  const [error, setError] = useState<string | null>(null);
  const [steps, setSteps] = useState<Step[]>([
    {
      id: "story",
      label: "Writing Story",
      description: "Creating a personalized adventure with LLM magic",
      status: "processing",
      icon: "📖",
    },
    {
      id: "illustrations",
      label: "Illustrating Pages",
      description: "Generating beautiful AI artwork for each scene",
      status: "pending",
      icon: "🎨",
    },
    {
      id: "narration",
      label: "Recording Narrator",
      description: "Creating AI-powered voice narration",
      status: "pending",
      icon: "🎙️",
    },
  ]);

  useEffect(() => {
    if (!jobId) return;

    // Polling function to check status from server.py
    const pollStatus = setInterval(async () => {
      try {
        const response = await fetch(
          `http://localhost:8000/api/status/${jobId}`,
        );
        const data = await response.json();

        if (data.error && data.error === "Not found") return;

        // Update the UI Stepper based on backend steps
        setSteps((prev) =>
          prev.map((step) => ({
            ...step,
            status: (data.steps?.[step.id] as StepStatus) || step.status,
          })),
        );

        // Handle Pipeline Completion
        if (data.overallStatus === "completed") {
          clearInterval(pollStatus);
          onComplete(data.finalResult);
        }

        // Handle Safety/Pipeline Failure
        if (data.overallStatus === "failed") {
          clearInterval(pollStatus);
          setError(
            data.error || "Magic failed. Please try a different prompt.",
          );
        }
      } catch (err) {
        console.error("Polling error:", err);
      }
    }, 2000); // Poll every 2 seconds

    return () => clearInterval(pollStatus);
  }, [jobId, onComplete]);

  return (
    <section className="min-h-screen bg-linear-to-b from-primary/5 via-background to-accent/5 py-16 px-4">
      <div className="max-w-2xl mx-auto">
        <div className="text-center mb-12">
          <h2 className="text-4xl md:text-5xl font-bold text-foreground mb-4">
            <span className="text-5xl animate-bounce inline-block mr-3">
              {error ? "⚠️" : "✨"}
            </span>
            {error ? "Magic Paused" : "Magic in Progress"}
          </h2>
          <p className="text-lg text-muted-foreground">
            {error
              ? "Safety Check found an issue"
              : `Creating a personalized story for ${childName}`}
          </p>
        </div>

        {error ? (
          <div className="bg-red-50 border border-red-200 rounded-3xl p-8 text-center text-red-700 shadow-sm">
            <p className="font-bold text-xl mb-2">Oops!</p>
            <p>{error}</p>
            <button
              onClick={() => window.location.reload()}
              className="mt-6 bg-red-600 text-white px-6 py-2 rounded-full font-semibold"
            >
              Try Again
            </button>
          </div>
        ) : (
          <>
            <div className="bg-white rounded-3xl shadow-soft-lg p-8 border border-border mb-8">
              <Stepper steps={steps} />
            </div>

            <div className="bg-accent/10 rounded-2xl p-6 border border-accent/20">
              <h3 className="font-semibold text-foreground mb-4 flex items-center">
                <span className="text-xl mr-2">💡</span>
                While we're creating magic...
              </h3>
              <ul className="space-y-2 text-muted-foreground text-sm">
                <li>✨ Qwen 2.5 is validating and writing your story</li>
                <li>
                  🎨 Your uploaded photo is being processed for FaceID
                  consistency
                </li>
                <li>🎙️ Audio narration is being synchronized with the text</li>
              </ul>
            </div>
          </>
        )}
      </div>
    </section>
  );
}

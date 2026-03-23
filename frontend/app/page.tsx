"use client";

import { useState } from "react";
import { Hero } from "@/components/Hero";
import { CreationForm } from "@/components/CreationForm";
import { ProcessView } from "@/components/ProcessView";
import { ResultReview } from "@/components/ResultReview";
import { StorybookReader } from "@/components/StorybookReader";
import { generateStorybookPdf } from "@/lib/generateStorybookPdf";

type AppState = "hero" | "creation" | "processing" | "review" | "reader";

interface StoryForm {
  childName: string;
  targetAge: string;
  storyPrompt: string;
  childPhoto: string | null;
}

interface StoryPage {
  text: string;
  image: string | null;
  audio?: string | null;
}

interface GeneratedStory {
  story: string;
  pages: StoryPage[];
  full_audio_url?: string | null;
}

export default function Home() {
  const [appState, setAppState] = useState<AppState>("hero");
  const [formData, setFormData] = useState<StoryForm | null>(null);
  const [generatedStory, setGeneratedStory] = useState<GeneratedStory | null>(
    null,
  );
  const [jobId, setJobId] = useState<string | null>(null);

  const handleGetStarted = () => setAppState("creation");

  const handleFormSubmit = async (form: StoryForm) => {
    setFormData(form);
    setAppState("processing");
    try {
      const formData = new FormData();
      formData.append("childName", form.childName);
      formData.append("targetAge", form.targetAge);
      formData.append("storyPrompt", form.storyPrompt);

      if (form.childPhoto) {
        const response = await fetch(form.childPhoto);
        const blob = await response.blob();
        formData.append("childPhoto", blob, "hero_photo.jpg");
      }

      const response = await fetch("http://localhost:8000/api/generate", {
        method: "POST",
        body: formData,
      });
      const data = await response.json();
      if (data.jobId) setJobId(data.jobId);
    } catch (error) {
      console.error("Connection to AI server failed:", error);
    }
  };

  const handleProcessingComplete = (story: GeneratedStory) => {
    setGeneratedStory(story);
    setAppState("review");
  };

  const handleApprove = (approved: boolean) => {
    if (approved) setAppState("reader");
  };

  const handleEditPrompt = () => {
    setAppState("creation");
    setFormData(null);
  };

  // PDF download
  const handleDownloadPdf = async () => {
    if (!generatedStory || !formData) return;
    await generateStorybookPdf({
      childName: formData.childName,
      pages: generatedStory.pages,
    });
  };

  // Audio download
  const handleDownloadAudio = () => {
    if (!generatedStory || !formData) return;

    const audioUrl =
      generatedStory.full_audio_url ??
      generatedStory.pages.find((p) => p.audio)?.audio ??
      null;

    if (!audioUrl) return;

    const a = document.createElement("a");
    a.href = audioUrl;
    const safeName = formData.childName.replace(/[^a-z0-9]/gi, "_");
    a.download = `${safeName}_magical_story_narration.wav`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
  };

  return (
    <main className="min-h-screen bg-linear-to-b from-background to-accent/10">
      {appState === "hero" && <Hero onGetStarted={handleGetStarted} />}

      {appState === "creation" && <CreationForm onSubmit={handleFormSubmit} />}

      {appState === "processing" && formData && (
        <ProcessView
          jobId={jobId}
          childName={formData.childName}
          onComplete={handleProcessingComplete}
        />
      )}

      {appState === "review" && generatedStory && formData && (
        <ResultReview
          childName={formData.childName}
          story={generatedStory.story}
          onApprove={handleApprove}
          onEditPrompt={handleEditPrompt}
        />
      )}

      {appState === "reader" && generatedStory && formData && (
        <StorybookReader
          childName={formData.childName}
          storyText={generatedStory.story}
          pages={generatedStory.pages}
          fullAudioUrl={generatedStory.full_audio_url ?? null}
          onDownloadPdf={handleDownloadPdf}
          onDownloadAudio={handleDownloadAudio}
        />
      )}
    </main>
  );
}

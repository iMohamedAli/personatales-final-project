import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "PersonaTales - AI Children's Storybook Generator",
  description:
    "Create personalized, magical stories for your child with AI-powered illustrations and narration",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body className="font-sans antialiased">{children}</body>
    </html>
  );
}

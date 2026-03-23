/**
 * generateStorybookPdf.ts
 * ─────────────────────────────────────────────────────────────────────────────
 * Requests a publication-quality PDF from the Python/reportlab backend.
 * Images are pre-fetched and base64-encoded on the frontend so the backend
 * never needs to make HTTP requests of its own (avoids timeout issues).
 *
 * Falls back to a simple client-side jsPDF layout if the backend is offline.
 */

export interface StoryPage {
  text: string;
  image?: string | null;
  audio?: string | null;
}

export interface PdfOptions {
  childName: string;
  bookTitle?: string;
  pages: StoryPage[];
}

const BACKEND = "http://localhost:8000";

async function toBase64DataUrl(src: string): Promise<string | null> {
  if (!src) return null;
  try {
    if (src.startsWith("data:")) return src;

    const res = await fetch(src);
    if (!res.ok) return null;
    const blob = await res.blob();
    return new Promise((resolve) => {
      const reader = new FileReader();
      reader.onloadend = () => resolve(reader.result as string);
      reader.onerror = () => resolve(null);
      reader.readAsDataURL(blob);
    });
  } catch {
    return null;
  }
}

async function downloadFromBackend(opts: PdfOptions): Promise<boolean> {
  try {
    // Pre-fetch all images to base64 in parallel so the backend gets
    // self-contained data and never needs to make outbound HTTP requests.
    const pagesWithBase64 = await Promise.all(
      opts.pages.map(async (p) => ({
        text: p.text,
        image: p.image ? await toBase64DataUrl(p.image) : null,
      })),
    );

    const payload = {
      child_name: opts.childName,
      book_title: opts.bookTitle ?? `${opts.childName}'s Magical Story`,
      pages: pagesWithBase64,
    };

    const res = await fetch(`${BACKEND}/api/pdf`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });

    if (!res.ok) return false;

    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    const safeName = opts.childName.replace(/[^a-z0-9]/gi, "_");
    a.download = `${safeName}_magical_story.pdf`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
    return true;
  } catch {
    return false;
  }
}

// Fallback, client-side jsPDF
async function downloadFallback(opts: PdfOptions): Promise<void> {
  const { jsPDF } = await import("jspdf");

  const doc = new jsPDF({ orientation: "landscape", unit: "mm", format: "a4" });
  const W = 297,
    H = 210,
    HALF = W / 2,
    M = 14;

  const PU: [number, number, number] = [72, 24, 155];
  const GOLD: [number, number, number] = [245, 200, 60];
  const CREAM: [number, number, number] = [253, 248, 235];
  const INK: [number, number, number] = [40, 25, 70];
  const LAV: [number, number, number] = [240, 230, 255];
  const MUTED: [number, number, number] = [140, 110, 170];

  const f = (rgb: [number, number, number]) =>
    doc.setFillColor(rgb[0], rgb[1], rgb[2]);
  const t = (rgb: [number, number, number]) =>
    doc.setTextColor(rgb[0], rgb[1], rgb[2]);

  // Cover
  f(PU);
  doc.rect(0, 0, W, H, "F");
  f([110, 55, 195]);
  doc.ellipse(W * 0.82, H * 0.14, 80, 80, "F");
  f([55, 18, 125]);
  doc.ellipse(W * 0.12, H * 0.82, 60, 60, "F");

  t([255, 215, 60]);
  doc.setFont("helvetica", "bold");
  doc.setFontSize(9);
  doc.text("A  M A G I C A L  S T O R Y  F O R", W / 2, H * 0.3, {
    align: "center",
  });

  t([255, 255, 255]);
  doc.setFontSize(36);
  doc.text(opts.childName, W / 2, H * 0.44, { align: "center" });

  doc.setDrawColor(GOLD[0], GOLD[1], GOLD[2]);
  doc.setLineWidth(0.6);
  doc.line(W / 2 - 40, H * 0.49, W / 2 + 40, H * 0.49);

  if (opts.bookTitle) {
    t([220, 195, 255]);
    doc.setFont("helvetica", "italic");
    doc.setFontSize(14);
    doc.text('"' + opts.bookTitle + '"', W / 2, H * 0.59, { align: "center" });
  }

  t([175, 145, 235]);
  doc.setFont("helvetica", "normal");
  doc.setFontSize(8);
  doc.text("PersonaTales", W / 2, H - 8, { align: "center" });

  // Story pages
  for (let i = 0; i < opts.pages.length; i++) {
    const page = opts.pages[i];
    doc.addPage();

    const flip = i % 2 === 1;
    const illX = flip ? HALF : 0;
    const txtX = flip ? 0 : HALF;

    // Illustration half
    f(LAV);
    doc.rect(illX, 0, HALF, H, "F");
    if (page.image) {
      const b64 = page.image.startsWith("data:")
        ? page.image
        : await toBase64DataUrl(page.image);
      if (b64) {
        try {
          const imgType = b64.startsWith("data:image/png") ? "PNG" : "JPEG";
          doc.addImage(
            b64,
            imgType,
            illX + 3,
            3,
            HALF - 6,
            H - 6,
            undefined,
            "FAST",
          );
        } catch {}
      }
    }

    // Purple spine stripe
    doc.setFillColor(100, 50, 180);
    doc.rect(flip ? illX : illX + HALF - 3, 0, 3, H, "F");

    // Text half
    f(CREAM);
    doc.rect(txtX, 0, HALF, H, "F");

    // Rainbow top stripe
    const sc: [number, number, number][] = [
      [192, 132, 252],
      [245, 158, 11],
      [52, 211, 153],
      [96, 165, 250],
    ];
    sc.forEach((c, si) => {
      doc.setFillColor(c[0], c[1], c[2]);
      doc.rect(txtX + si * (HALF / 4), H - 3, HALF / 4, 3, "F");
    });

    // Drop cap
    const first = page.text[0] ?? "";
    const rest = page.text.slice(1);
    t([200, 140, 30]);
    doc.setFont("helvetica", "bold");
    doc.setFontSize(30);
    doc.text(first, txtX + M, H - M - 2);

    // Body text
    t(INK);
    doc.setFont("helvetica", "normal");
    doc.setFontSize(12);
    const bodyLines = doc.splitTextToSize(rest, HALF - M * 2 - 10);
    let ty = H - M - 10;
    for (const line of bodyLines) {
      if (ty < M + 10) break;
      doc.text(line, txtX + M + 10, ty);
      ty -= 7.5;
    }

    // Page number
    t(MUTED);
    doc.setFont("helvetica", "normal");
    doc.setFontSize(8);
    doc.text(`${i + 1}  ·  ${opts.pages.length}`, txtX + HALF / 2, M / 2 + 3, {
      align: "center",
    });
  }

  // Back cover
  doc.addPage();
  f(PU);
  doc.rect(0, 0, W, H, "F");
  f([55, 18, 125]);
  doc.ellipse(W * 0.18, H * 0.28, 70, 70, "F");
  f([115, 58, 198]);
  doc.ellipse(W * 0.86, H * 0.72, 65, 65, "F");

  t(GOLD);
  doc.setFont("helvetica", "bold");
  doc.setFontSize(28);
  doc.text("The End", W / 2, H / 2 + 6, { align: "center" });
  t([200, 170, 255]);
  doc.setFont("helvetica", "italic");
  doc.setFontSize(11);
  doc.text("A story made with love for " + opts.childName, W / 2, H / 2 + 22, {
    align: "center",
  });
  t([175, 145, 235]);
  doc.setFont("helvetica", "normal");
  doc.setFontSize(8);
  doc.text("PersonaTales", W / 2, H - 10, { align: "center" });

  const safeName = opts.childName.replace(/[^a-z0-9]/gi, "_");
  doc.save(safeName + "_magical_story.pdf");
}

export async function generateStorybookPdf(opts: PdfOptions): Promise<void> {
  const ok = await downloadFromBackend(opts);
  if (!ok) {
    console.warn("[PDF] Backend unavailable — using client-side fallback.");
    await downloadFallback(opts);
  }
}

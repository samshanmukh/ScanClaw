import type { Metadata } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import "./globals.css";

const geist = Geist({ subsets: ["latin"], variable: "--font-geist" });
const geistMono = Geist_Mono({ subsets: ["latin"], variable: "--font-geist-mono" });

export const metadata: Metadata = {
  title: "Scanclaw — Local AI Compliance Gatekeeper",
  description:
    "An always-on AI agent that inspects every file the instant it lands — detecting exposed sensitive data entirely on-device, with zero cloud dependency. Hermes 3 · Dell GB10.",
  keywords: [
    "DLP",
    "compliance",
    "PII",
    "GDPR",
    "HIPAA",
    "local LLM",
    "on-device",
    "Ollama",
    "OpenClaw",
  ],
  openGraph: {
    title: "Scanclaw — Local AI Compliance Gatekeeper",
    description:
      "Detect exposed sensitive data on-device, with zero cloud dependency.",
    type: "website",
  },
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className={`${geist.variable} ${geistMono.variable}`}>
      <body>{children}</body>
    </html>
  );
}

import "@fontsource-variable/hanken-grotesk";
import "./globals.css";
import type { Metadata } from "next";
import type { ReactNode } from "react";

export const metadata: Metadata = { title: "Agency OS", description: "Run an AI-staffed agency from one place." };

export default function RootLayout({ children }: { children: ReactNode }) {
  return <html lang="en-AU"><body>{children}</body></html>;
}

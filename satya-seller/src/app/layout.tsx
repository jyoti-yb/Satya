import type { Metadata } from "next";
import { PanelProvider } from "@/components/layout/panel-context";
import { AuthProvider } from "@/lib/auth";
import "./globals.css";

export const metadata: Metadata = {
  title: "Satya — Seller Studio",
  description: "Catch the listing mistakes that cause returns, before your product ships.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="h-full antialiased">
      <body className="min-h-full flex flex-col font-sans">
        <AuthProvider>
          <PanelProvider>{children}</PanelProvider>
        </AuthProvider>
      </body>
    </html>
  );
}

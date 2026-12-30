import type { Metadata } from "next";
import "./globals.css";
import { LocaleHydrator } from "@/components/locale-hydrator";

export const metadata: Metadata = {
  title: "Mekong Pavilion Venues — Event, Meeting Room & Hall Reservation",
  description: "Book meeting rooms, split halls, coffee breaks and AV equipment across Phnom Penh and Siem Reap.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <head>
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous" />
        <link
          href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Noto+Sans+Khmer:wght@400;500;600;700&display=swap"
          rel="stylesheet"
        />
      </head>
      <body>
        <LocaleHydrator>{children}</LocaleHydrator>
      </body>
    </html>
  );
}

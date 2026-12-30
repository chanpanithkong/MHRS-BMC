import type { Metadata } from "next";
import "./globals.css";
import { AuthProvider } from "@/components/auth-provider";
import { LocaleHydrator } from "@/components/locale-hydrator";

export const metadata: Metadata = {
  title: "Mekong Pavilion Venues — Admin Console",
  description: "Event, Meeting Room & Hall Reservation System — Staff Operations Console",
};

const PREPAINT_SCRIPT = `
(function(){
  try {
    var t = localStorage.getItem('emrs_admin_theme');
    if (t === 'dark') {
      document.documentElement.classList.add('dark');
      document.documentElement.setAttribute('data-theme', 'dark');
    }
    var a = localStorage.getItem('emrs_admin_accent') || 'emerald';
    document.documentElement.setAttribute('data-accent', a);
    var f = localStorage.getItem('emrs_admin_font') || 'md';
    document.documentElement.setAttribute('data-font', f);
  } catch (e) {}
})();
`;

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head>
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous" />
        <link
          href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Noto+Sans+Khmer:wght@400;500;600;700&display=swap"
          rel="stylesheet"
        />
        <script dangerouslySetInnerHTML={{ __html: PREPAINT_SCRIPT }} />
      </head>
      <body>
        <LocaleHydrator>
          <AuthProvider>{children}</AuthProvider>
        </LocaleHydrator>
      </body>
    </html>
  );
}

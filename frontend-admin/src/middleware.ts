import { NextRequest, NextResponse } from "next/server";

const LOCALES = ["en", "km", "zh"];

export function middleware(request: NextRequest) {
  const { pathname } = request.nextUrl;
  if (
    pathname.startsWith("/_next") ||
    pathname.startsWith("/api") ||
    pathname.startsWith("/health") ||
    pathname.includes(".")
  ) {
    return NextResponse.next();
  }

  // Redirect /kh/* alias (from SRS) to /km/*
  if (pathname === "/kh" || pathname.startsWith("/kh/")) {
    const rest = pathname.slice(3) || "/";
    const url = request.nextUrl.clone();
    url.pathname = `/km${rest === "/" ? "" : rest}`;
    return NextResponse.redirect(url);
  }

  const seg = pathname.split("/")[1];
  if (LOCALES.includes(seg)) {
    const rest = pathname.slice(seg.length + 1) || "/";
    const url = request.nextUrl.clone();
    url.pathname = rest;
    const res = NextResponse.rewrite(url);
    res.cookies.set("emrs_admin_locale", seg, { path: "/", sameSite: "lax" });
    return res;
  }

  return NextResponse.next();
}

export const config = {
  matcher: ["/((?!_next/static|_next/image|favicon.ico).*)"],
};

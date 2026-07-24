import { cookies } from "next/headers";
import { NextResponse } from "next/server";
import { backendUrl, SESSION_COOKIE_NAME } from "@/lib/server";

export async function GET() {
  const cookieStore = await cookies();
  const token = cookieStore.get(SESSION_COOKIE_NAME)?.value;
  if (!token) {
    return NextResponse.json({ authenticated: false }, { status: 401 });
  }

  try {
    const response = await fetch(`${backendUrl()}/api/v1/auth/me`, {
      cache: "no-store",
      headers: {
        Accept: "application/json",
        Authorization: `Bearer ${token}`,
      },
    });
    if (!response.ok) {
      cookieStore.delete(SESSION_COOKIE_NAME);
      return NextResponse.json({ authenticated: false }, { status: 401 });
    }
    return NextResponse.json(await response.json());
  } catch {
    return NextResponse.json(
      { detail: "Não foi possível validar a sessão." },
      { status: 502 },
    );
  }
}

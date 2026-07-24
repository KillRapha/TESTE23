import { cookies } from "next/headers";
import { NextResponse } from "next/server";
import { backendUrl, SESSION_COOKIE_NAME } from "@/lib/server";

export async function POST() {
  const cookieStore = await cookies();
  const sessionToken = cookieStore.get(SESSION_COOKIE_NAME)?.value;
  if (!sessionToken) {
    return NextResponse.json({ detail: "Sessão não autenticada." }, { status: 401 });
  }

  try {
    const response = await fetch(`${backendUrl()}/api/v1/auth/exchange`, {
      method: "POST",
      cache: "no-store",
      headers: {
        Accept: "application/json",
        Authorization: `Bearer ${sessionToken}`,
        "X-Requested-With": "PlanilhaFlow",
      },
    });
    const body = await response.json();
    if (!response.ok) {
      if (response.status === 401) cookieStore.delete(SESSION_COOKIE_NAME);
      return NextResponse.json(body, { status: response.status });
    }
    return NextResponse.json(body);
  } catch {
    return NextResponse.json(
      { detail: "A API não está disponível para autorizar o envio." },
      { status: 502 },
    );
  }
}

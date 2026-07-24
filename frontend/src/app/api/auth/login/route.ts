import { cookies } from "next/headers";
import { NextResponse } from "next/server";
import { backendUrl, secureCookie, SESSION_COOKIE_NAME } from "@/lib/server";
import type { ApiErrorBody } from "@/types/api";

interface LoginTokenResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
}

export async function POST(request: Request) {
  let credentials: { username?: string; password?: string };
  try {
    credentials = (await request.json()) as { username?: string; password?: string };
  } catch {
    return NextResponse.json({ detail: "Dados de acesso inválidos." }, { status: 400 });
  }

  if (!credentials.username?.trim() || !credentials.password) {
    return NextResponse.json(
      { detail: "Informe usuário e senha." },
      { status: 422 },
    );
  }

  try {
    const response = await fetch(`${backendUrl()}/api/v1/auth/login`, {
      method: "POST",
      cache: "no-store",
      headers: {
        Accept: "application/json",
        "Content-Type": "application/json",
        "X-Requested-With": "PlanilhaFlow",
      },
      body: JSON.stringify({
        username: credentials.username.trim(),
        password: credentials.password,
      }),
    });

    const body = (await response.json()) as LoginTokenResponse | ApiErrorBody;
    if (!response.ok) {
      return NextResponse.json(body, { status: response.status });
    }

    const token = body as LoginTokenResponse;
    const cookieStore = await cookies();
    cookieStore.set(SESSION_COOKIE_NAME, token.access_token, {
      httpOnly: true,
      secure: secureCookie(),
      sameSite: "lax",
      path: "/",
      maxAge: token.expires_in,
    });

    return NextResponse.json({
      authenticated: true,
      expires_in: token.expires_in,
    });
  } catch {
    return NextResponse.json(
      { detail: "A API não está disponível. Verifique se o backend está em execução." },
      { status: 502 },
    );
  }
}

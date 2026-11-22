import type {
  AuthUser,
  DomainKey,
  ModuleDetails,
  PredictionResult,
  ReportExtractionResponse,
} from '../shared/types';

const TOKEN_STORAGE_KEY = 'arogya_dristhi_session_token';

export function getStoredToken(): string | null {
  try {
    return sessionStorage.getItem(TOKEN_STORAGE_KEY);
  } catch {
    return null;
  }
}

export function setStoredToken(token: string | null): void {
  try {
    if (token) {
      sessionStorage.setItem(TOKEN_STORAGE_KEY, token);
    } else {
      sessionStorage.removeItem(TOKEN_STORAGE_KEY);
    }
  } catch {
    // Ignore storage unavailability
  }
}

async function apiFetch<T>(url: string, options: RequestInit = {}): Promise<T> {
  const token = getStoredToken();
  const headers = new Headers(options.headers || {});
  headers.set('Accept', 'application/json');
  if (options.body && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json');
  }
  if (token) {
    headers.set('Authorization', `Bearer ${token}`);
  }

  const res = await fetch(url, { ...options, headers });
  const text = await res.text();
  let data: Record<string, unknown> = {};
  try {
    data = text ? (JSON.parse(text) as Record<string, unknown>) : {};
  } catch {
    data = {};
  }

  if (!res.ok) {
    const detail =
      (typeof data.detail === 'string' && data.detail) ||
      (typeof data.title === 'string' && data.title) ||
      `Request failed with status ${res.status}`;
    const err = new Error(detail) as Error & { status?: number; code?: string };
    err.status = res.status;
    err.code = typeof data.code === 'string' ? data.code : undefined;
    throw err;
  }

  return data as T;
}

export async function getAuthConfig(): Promise<{ auth_mode: 'supabase' | 'local' }> {
  return apiFetch('/api/auth/config');
}

export async function signIn(
  email: string,
  password: string,
): Promise<{ accessToken: string; user: AuthUser }> {
  const res = await apiFetch<{ accessToken: string; user: AuthUser }>('/api/auth/signin', {
    method: 'POST',
    body: JSON.stringify({ email, password }),
  });
  setStoredToken(res.accessToken);
  return res;
}

export async function verifySession(): Promise<{ user: AuthUser }> {
  return apiFetch('/api/auth/session');
}

export async function signOut(): Promise<void> {
  try {
    await apiFetch('/api/auth/signout', { method: 'POST' });
  } finally {
    setStoredToken(null);
  }
}

export async function fetchDomains(): Promise<{ items: ModuleDetails[]; max_upload_mb: number }> {
  return apiFetch('/api/v1/domains');
}

export async function fetchDomainDetails(domainKey: DomainKey): Promise<ModuleDetails> {
  return apiFetch(`/api/v1/domains/${domainKey}`);
}

export async function extractReport(
  domainKey: DomainKey,
  fileName: string,
  content: string,
): Promise<ReportExtractionResponse> {
  return apiFetch(`/api/v1/domains/${domainKey}/report-extractions`, {
    method: 'POST',
    body: JSON.stringify({ fileName, content }),
  });
}

export async function runPredictionRequest(
  domainKey: DomainKey,
  inputs: Record<string, unknown>,
): Promise<PredictionResult> {
  return apiFetch(`/api/v1/domains/${domainKey}/predictions`, {
    method: 'POST',
    body: JSON.stringify({ inputs }),
  });
}

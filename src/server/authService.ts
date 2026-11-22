import crypto from 'node:crypto';
import type { AuthUser } from '../shared/types.js';

interface SessionRecord {
  user: AuthUser;
  createdAt: number;
}

// Ephemeral in-memory session store (no health data is ever stored here)
const localSessions = new Map<string, SessionRecord>();

function getSupabaseConfig(): { url: string; key: string } | null {
  const url = process.env.SUPABASE_URL?.trim();
  const key = (process.env.SUPABASE_PUBLISHABLE_KEY || process.env.SUPABASE_ANON_KEY)?.trim();
  if (!url || !key) return null;
  return { url: url.replace(/\/+$/, ''), key };
}

export function isSupabaseConfigured(): boolean {
  return getSupabaseConfig() !== null;
}

export async function signInWithEmailPassword(
  email: string,
  password: string,
): Promise<{ accessToken: string; user: AuthUser }> {
  const cleanEmail = email.trim();
  if (!cleanEmail || !password) {
    throw new Error('Please enter both your email address and password.');
  }

  const supabase = getSupabaseConfig();
  if (supabase) {
    const res = await fetch(`${supabase.url}/auth/v1/token?grant_type=password`, {
      method: 'POST',
      headers: {
        apikey: supabase.key,
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ email: cleanEmail, password }),
    });

    const data = (await res.json()) as Record<string, any>;
    if (!res.ok || !data.access_token || !data.user) {
      const msg = data.error_description || data.msg || data.message || 'Invalid login credentials';
      throw new Error(msg);
    }

    return {
      accessToken: String(data.access_token),
      user: {
        id: String(data.user.id),
        email: String(data.user.email || cleanEmail),
        mode: 'supabase',
      },
    };
  }

  // Local session authentication mode (when Supabase env vars are not set)
  if (!cleanEmail.includes('@') || password.length < 4) {
    throw new Error('Invalid login credentials. Enter a valid email and password (min 4 characters).');
  }

  const token = `local_${crypto.randomBytes(24).toString('hex')}`;
  const user: AuthUser = {
    id: `local_${crypto.createHash('sha256').update(cleanEmail).digest('hex').slice(0, 12)}`,
    email: cleanEmail,
    mode: 'local',
  };
  localSessions.set(token, { user, createdAt: Date.now() });

  return { accessToken: token, user };
}

export async function verifyAccessToken(token: string): Promise<AuthUser | null> {
  if (!token) return null;

  const supabase = getSupabaseConfig();
  if (supabase && !token.startsWith('local_')) {
    const res = await fetch(`${supabase.url}/auth/v1/user`, {
      method: 'GET',
      headers: {
        apikey: supabase.key,
        Authorization: `Bearer ${token}`,
      },
    });
    if (!res.ok) {
      return null;
    }
    const data = (await res.json()) as Record<string, any>;
    if (!data?.id) return null;
    return {
      id: String(data.id),
      email: String(data.email || ''),
      mode: 'supabase',
    };
  }

  const record = localSessions.get(token);
  return record ? record.user : null;
}

export function revokeAccessToken(token: string): void {
  if (token) {
    localSessions.delete(token);
  }
}

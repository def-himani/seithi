import { createClient as createSupabaseClient, type SupabaseClient } from "@supabase/supabase-js";

let _client: SupabaseClient | null = null;

export function createClient(): SupabaseClient {
  const url = (process.env.NEXT_PUBLIC_SUPABASE_URL || "https://example.com").trim();
  const anon = (process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY || "public-anon-key").trim();
  if (typeof window === "undefined") {
    return createSupabaseClient(url, anon, {
      auth: { persistSession: false, autoRefreshToken: false }
    });
  }
  if (!_client) {
    _client = createSupabaseClient(url, anon, {
      auth: { persistSession: true, autoRefreshToken: true }
    });
  }
  return _client;
}

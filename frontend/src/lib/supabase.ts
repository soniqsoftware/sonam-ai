import { createClient, type SupabaseClient } from "@supabase/supabase-js";

const url = import.meta.env.VITE_SUPABASE_URL as string | undefined;
const anon = import.meta.env.VITE_SUPABASE_ANON_KEY as string | undefined;

/** Publishable/anon key only — the service_role key must never reach the browser. */
export const supabase: SupabaseClient | null =
  url && anon && !url.includes("YOUR_PROJECT") ? createClient(url, anon) : null;

export const supabaseConfigured = Boolean(supabase);

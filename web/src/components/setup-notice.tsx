export function SetupNotice() {
  return (
    <div className="grid max-w-xl gap-3 text-sm leading-6">
      <p className="text-lg font-medium text-ink">Configuration required</p>
      <p className="text-muted">
        Sign-in uses Supabase Auth. Set SUPABASE_URL, SUPABASE_ANON_KEY, and API_URL for the web app, and
        DATABASE_URL for the API. Leave SUPABASE_JWT_SECRET empty unless the project still signs with HS256.
        See the root .env.example.
      </p>
    </div>
  );
}

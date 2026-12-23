import useSWR, { type SWRConfiguration } from "swr";

export class ApiError extends Error {
  constructor(public status: number, message: string) { super(message); }
}

function describe(detail: unknown): string {
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return detail.map((d) => {
      const field = String(d.loc?.at(-1) ?? "").replaceAll("_", " ");
      return `${field ? `${field}: ` : ""}${String(d.msg).replace(/^Value error, /, "")}`;
    }).join(". ");
  }
  return "Something went wrong on the server. Try again.";
}

export async function api<T = unknown>(path: string, method = "GET", body?: unknown): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`/api${path}`, {
      method,
      headers: { "X-Agency-OS": "1", ...(body === undefined ? {} : { "Content-Type": "application/json" }) },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError(0, "Can't reach Agency OS. Check your connection and try again.");
  }
  if (response.status === 401 && !path.startsWith("/auth") && location.pathname !== "/sign-in") {
    location.assign("/sign-in");
  }
  if (response.status === 204) return undefined as T;
  const data = await response.json().catch(() => null);
  if (!response.ok) throw new ApiError(response.status, describe(data?.detail));
  return data as T;
}

export function useApi<T>(path: string | null, options?: SWRConfiguration) {
  return useSWR<T, ApiError>(path, (p: string) => api<T>(p), { shouldRetryOnError: false, ...options });
}

/** For screens that show live work. */
export const live: SWRConfiguration = { refreshInterval: 4000 };

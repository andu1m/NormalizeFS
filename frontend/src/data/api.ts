/**
 * API client for the NormalizeFS backend.
 * Fetches real supplier data from the FastAPI server.
 */
import { Supplier, Signal, ChangeEvent } from '../types';

const API_BASE = process.env.REACT_APP_API_URL || 'http://localhost:8000';

let _suppliersCache: Supplier[] | null = null;
let _cacheTimestamp: number = 0;
const CACHE_TTL = 60_000; // 1 minute

/**
 * Fetch all supplier reports from the backend.
 * Caches results for 1 minute to avoid hammering the API on page navigations.
 */
export async function fetchSuppliers(): Promise<Supplier[]> {
  const now = Date.now();
  if (_suppliersCache && now - _cacheTimestamp < CACHE_TTL) {
    return _suppliersCache;
  }

  try {
    const res = await fetch(`${API_BASE}/api/suppliers`);
    if (!res.ok) throw new Error(`API error: ${res.status}`);
    const data: Supplier[] = await res.json();
    _suppliersCache = data;
    _cacheTimestamp = now;
    return data;
  } catch (err) {
    console.error('[API] Failed to fetch suppliers:', err);
    // Return cache if available, even if stale
    if (_suppliersCache) return _suppliersCache;
    return [];
  }
}

/**
 * Find a single supplier by ID from the cached list.
 */
export async function fetchSupplierById(id: string): Promise<Supplier | undefined> {
  const suppliers = await fetchSuppliers();
  return suppliers.find(s => s.id === id);
}

/**
 * Get all signals across all suppliers.
 */
export async function fetchAllSignals(): Promise<Signal[]> {
  const suppliers = await fetchSuppliers();
  const all: Signal[] = [];
  for (const s of suppliers) {
    all.push(...s.signals);
  }
  return all.sort((a, b) => new Date(b.date).getTime() - new Date(a.date).getTime());
}

/**
 * Get all change events across all suppliers.
 */
export async function fetchAllChanges(): Promise<ChangeEvent[]> {
  const suppliers = await fetchSuppliers();
  const all: ChangeEvent[] = [];
  for (const s of suppliers) {
    all.push(...s.changes);
  }
  return all.sort((a, b) => new Date(b.detectedAt).getTime() - new Date(a.detectedAt).getTime());
}

/**
 * Trigger a pipeline refresh on the backend.
 */
export async function refreshPipeline(): Promise<Supplier[]> {
  const res = await fetch(`${API_BASE}/api/suppliers/refresh`, { method: 'POST' });
  if (!res.ok) throw new Error(`Refresh failed: ${res.status}`);
  const data: Supplier[] = await res.json();
  _suppliersCache = data;
  _cacheTimestamp = Date.now();
  return data;
}

/**
 * Invalidate the client-side cache.
 */
export function invalidateCache(): void {
  _suppliersCache = null;
  _cacheTimestamp = 0;
}

/**
 * Run the full pipeline on an arbitrary company by name.
 * Returns a SupplierReport without persisting anything.
 */
export async function analyzeCompany(name: string, country?: string): Promise<Supplier> {
  const res = await fetch(`${API_BASE}/api/analyze`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ name, country: country ?? '' }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail ?? `Analysis failed: ${res.status}`);
  }
  return res.json();
}

/**
 * Persist a company to the watchlist and run the pipeline for it.
 * Invalidates the suppliers cache so the new entry appears on next fetch.
 */
export async function addToWatchlist(
  name: string,
  country: string = '',
  countryName: string = ''
): Promise<Supplier> {
  const res = await fetch(`${API_BASE}/api/watchlist`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ name, country, country_name: countryName }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail ?? `Watchlist add failed: ${res.status}`);
  }
  const supplier: Supplier = await res.json();
  // Invalidate cache so the new watchlist entry appears in /suppliers
  invalidateCache();
  return supplier;
}

/**
 * Fetch alternative supplier recommendations for a given supplier ID.
 * Returns internal portfolio matches + LLM-generated suggestions.
 */
export async function fetchAlternatives(supplierId: string): Promise<import('../types').AlternativesResponse> {
  const res = await fetch(`${API_BASE}/api/suppliers/${supplierId}/alternatives`);
  if (!res.ok) throw new Error(`Alternatives fetch failed: ${res.status}`);
  return res.json();
}

/**
 * Delete a supplier by ID from the backend caches and watchlist.
 * Invalidates the local cache.
 */
export async function deleteSupplier(supplierId: string): Promise<void> {
  const res = await fetch(`${API_BASE}/api/suppliers/${supplierId}`, {
    method: 'DELETE',
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail ?? `Delete failed: ${res.status}`);
  }
  invalidateCache();
}

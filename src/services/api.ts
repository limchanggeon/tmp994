import type {
  AnalyzeResponse,
  BuildingRiskResponse,
  SOPContextResponse,
  ApiIncident,
  IncidentDetailResponse,
  CctvItem,
  BuildingLedgerInfo,
} from '../types';

// ── 엔드포인트 ───────────────────────────────────────────────
// /api/*       → Vite proxy → localhost:8000
// /audio/*     → Vite proxy → localhost:3001/api/*

export async function analyzeIncident(
  userInput: string,
  address?: string | null,
): Promise<AnalyzeResponse | null> {
  try {
    const res = await fetch('/api/analyze', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ user_input: userInput, address: address ?? null }),
    });
    if (!res.ok) return null;
    return await res.json();
  } catch {
    return null;
  }
}

export async function getIncidents(limit = 20): Promise<ApiIncident[]> {
  try {
    const res = await fetch(`/api/incidents?limit=${limit}`);
    if (!res.ok) return [];
    const data = await res.json();
    // app.py returns { incidents: [...], total: N }
    if (Array.isArray(data)) return data;
    if (Array.isArray(data?.incidents)) return data.incidents;
    return [];
  } catch {
    return [];
  }
}

export async function getIncidentDetail(id: number): Promise<IncidentDetailResponse | null> {
  try {
    const res = await fetch(`/api/incidents/${id}`);
    if (!res.ok) return null;
    return await res.json();
  } catch {
    return null;
  }
}

export async function getIncidentResult(id: number): Promise<IncidentDetailResponse | null> {
  try {
    const res = await fetch(`/audio/reports/${id}/result`);
    if (!res.ok) return null;
    return await res.json();
  } catch {
    return null;
  }
}

export async function getBuildingRisk(
  lat: number,
  lng: number,
): Promise<BuildingRiskResponse | null> {
  try {
    const res = await fetch('/api/building-risk', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ lat, lng }),
    });
    if (!res.ok) return null;
    return await res.json();
  } catch {
    return null;
  }
}

export async function getSopContext(): Promise<SOPContextResponse | null> {
  try {
    const res = await fetch('/api/sop-context');
    if (!res.ok) return null;
    return await res.json();
  } catch {
    return null;
  }
}

export async function uploadAudio(
  file: File,
  address?: string,
): Promise<{ incidentId: number; transcript: string } | null> {
  try {
    const form = new FormData();
    form.append('audio', file);
    if (address) form.append('address', address);
    form.append('language', 'ko');
    form.append('send_to_ml', 'true');
    const res = await fetch('/audio/reports/audio', { method: 'POST', body: form });
    if (!res.ok) return null;
    return await res.json();
  } catch {
    return null;
  }
}

export async function checkHealth(): Promise<boolean> {
  try {
    const res = await fetch('/api/health');
    return res.ok;
  } catch {
    return false;
  }
}

export async function getMapConfig(): Promise<{ vworld_key: string } | null> {
  try {
    const res = await fetch('/api/map-config');
    if (!res.ok) return null;
    return await res.json();
  } catch {
    return null;
  }
}

export async function getCctv(
  lat: number,
  lng: number,
  radiusKm = 20,
): Promise<CctvItem[]> {
  try {
    const res = await fetch(`/api/cctv?lat=${lat}&lng=${lng}&radius_km=${radiusKm}`);
    if (!res.ok) return [];
    const data = await res.json();
    return Array.isArray(data?.cctvs) ? data.cctvs : [];
  } catch {
    return [];
  }
}

export async function getBuildingLedger(
  lat: number,
  lng: number,
): Promise<BuildingLedgerInfo | null> {
  try {
    const res = await fetch('/api/building-ledger', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ lat, lng }),
    });
    if (!res.ok) return null;
    return await res.json();
  } catch {
    return null;
  }
}

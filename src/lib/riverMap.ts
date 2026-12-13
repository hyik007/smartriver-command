export const SUNGAI_TIRAM_BOX = {
  id: 'NODE-01',
  name: 'NODE-01 Solar Sensor Box (Riverbank)',
  lat: 1.59761,
  lon: 103.81926,
} as const;

export function getLiveBoxCoords(
  devices?: Record<string, { lat?: number; lng?: number; lon?: number; name?: string }>,
  activeDeviceId?: string,
  boxLocation?: { device_id?: string; lat?: number; lon?: number; name?: string } | null
): { lat: number; lon: number; name: string } {
  if (
    boxLocation &&
    typeof boxLocation.lat === 'number' &&
    typeof boxLocation.lon === 'number' &&
    Number.isFinite(boxLocation.lat) &&
    Number.isFinite(boxLocation.lon)
  ) {
    return {
      lat: boxLocation.lat,
      lon: boxLocation.lon,
      name: boxLocation.name || SUNGAI_TIRAM_BOX.name,
    };
  }
  const devId = activeDeviceId || SUNGAI_TIRAM_BOX.id;
  const node = devices?.[devId] || devices?.[SUNGAI_TIRAM_BOX.id];
  const nodeLat = typeof node?.lat === 'number' && Number.isFinite(node.lat) ? node.lat : undefined;
  const nodeLon =
    typeof node?.lon === 'number' && Number.isFinite(node.lon)
      ? node.lon
      : typeof node?.lng === 'number' && Number.isFinite(node.lng)
        ? node.lng
        : undefined;
  if (nodeLat !== undefined && nodeLon !== undefined) {
    return {
      lat: nodeLat,
      lon: nodeLon,
      name: node?.name || SUNGAI_TIRAM_BOX.name,
    };
  }
  return {
    lat: SUNGAI_TIRAM_BOX.lat,
    lon: SUNGAI_TIRAM_BOX.lon,
    name: SUNGAI_TIRAM_BOX.name,
  };
}

export function formatGeocodedPlace(
  address: Record<string, string | undefined> | undefined,
  displayName: string | undefined,
  lat: number,
  lon: number
): string {
  const fallback = `Relocated Site (${lat.toFixed(4)}, ${lon.toFixed(4)})`;
  if (address) {
    const primary = (
      address.waterway ||
      address.road ||
      address.neighbourhood ||
      address.suburb ||
      address.village ||
      address.town ||
      ''
    ).trim();
    const secondary = (
      address.city_district ||
      address.city ||
      address.state ||
      ''
    ).trim();
    const parts = [primary, secondary].filter(
      (part, idx, arr) => part.length > 0 && arr.indexOf(part) === idx
    );
    if (parts.length > 0) {
      const label = parts.join(' · ');
      return label.length <= 48 ? label : `${label.slice(0, 45).trimEnd()}...`;
    }
  }
  if (displayName) {
    const commaParts = displayName
      .split(',')
      .map((s) => s.trim())
      .filter((part, idx, arr) => part.length > 0 && arr.indexOf(part) === idx)
      .slice(0, 2);
    if (commaParts.length > 0) {
      const label = commaParts.join(' · ');
      return label.length <= 48 ? label : `${label.slice(0, 45).trimEnd()}...`;
    }
  }
  return fallback;
}

export async function reverseGeocodeBoxName(lat: number, lon: number): Promise<string> {
  const fallback = `Relocated Site (${lat.toFixed(4)}, ${lon.toFixed(4)})`;
  try {
    const url = `https://nominatim.openstreetmap.org/reverse?format=jsonv2&lat=${encodeURIComponent(
      lat
    )}&lon=${encodeURIComponent(lon)}&zoom=16&addressdetails=1`;
    const res = await fetch(url, {
      headers: { Accept: 'application/json' },
      signal: AbortSignal.timeout(3500),
    });
    if (!res.ok) return fallback;
    const data = (await res.json()) as {
      address?: Record<string, string | undefined>;
      display_name?: string;
    };
    return formatGeocodedPlace(data.address, data.display_name, lat, lon);
  } catch {
    return fallback;
  }
}

export const SUNGAI_TIRAM_WAREHOUSE = {
  id: 'HQ-WAREHOUSE',
  name: 'HQ Central Warehouse Depot',
  lat: 1.6005,
  lon: 103.8185,
} as const;

/** Real OpenStreetMap waterway centerline coordinates for Sungai Tiram (NW upstream to SE downstream). */
export const SUNGAI_TIRAM_RIVER_POLYLINE: Array<[number, number]> = [
  [1.60771, 103.79833],
  [1.6075, 103.80137],
  [1.60537, 103.80262],
  [1.60436, 103.80442],
  [1.6038, 103.80679],
  [1.60235, 103.80881],
  [1.60132, 103.80998],
  [1.60034, 103.81129],
  [1.59948, 103.81389],
  [1.59976, 103.81493],
  [1.599, 103.81575],
  [1.59742, 103.81715],
  [1.59681, 103.81816],
  [1.5968, 103.81857],
  [1.5974, 103.81898],
  [1.59761, 103.81926],
  [1.59744, 103.81972],
  [1.5975, 103.8211],
  [1.59684, 103.82337],
  [1.59709, 103.82452],
  [1.59658, 103.82624],
  [1.59603, 103.82945],
  [1.59743, 103.83538],
  [1.59597, 103.83985],
  [1.58417, 103.8849],
];

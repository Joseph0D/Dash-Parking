export interface GeocodedLocation {
  address: string;
  latitude: number;
  longitude: number;
}

interface PhotonFeature {
  geometry?: { coordinates?: number[] };
  properties?: {
    city?: string;
    country?: string;
    district?: string;
    housenumber?: string;
    locality?: string;
    name?: string;
    state?: string;
    street?: string;
  };
}

interface PhotonResponse {
  features?: PhotonFeature[];
}

interface NominatimResult {
  display_name?: string;
  lat?: string;
  lon?: string;
}

const PHOTON_URL = "https://photon.komoot.io";
const NOMINATIM_URL = "https://nominatim.openstreetmap.org";
const COLOMBIA_BOUNDS = "-82,-5,-66,14";
const REQUEST_TIMEOUT_MS = 10_000;

async function fetchJson<T>(url: string): Promise<T> {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);
  try {
    const response = await fetch(url, { signal: controller.signal });
    if (!response.ok) throw new Error(`El servicio de direcciones respondió ${response.status}.`);
    return (await response.json()) as T;
  } finally {
    clearTimeout(timeout);
  }
}

function photonAddress(properties: PhotonFeature["properties"]): string {
  if (!properties) return "";
  const street = properties.street
    ? [properties.housenumber, properties.street].filter(Boolean).join(" ")
    : properties.name;
  return [
    street,
    properties.district,
    properties.city ?? properties.locality,
    properties.state,
    properties.country,
  ]
    .filter((part, index, parts): part is string => Boolean(part) && parts.indexOf(part) === index)
    .join(", ");
}

function fromPhoton(feature: PhotonFeature | undefined): GeocodedLocation | null {
  const coordinates = feature?.geometry?.coordinates;
  const longitude = coordinates?.[0];
  const latitude = coordinates?.[1];
  const address = photonAddress(feature?.properties);
  if (
    !address ||
    typeof latitude !== "number" ||
    typeof longitude !== "number" ||
    !Number.isFinite(latitude) ||
    !Number.isFinite(longitude)
  ) {
    return null;
  }
  return { address, latitude, longitude };
}

function fromNominatim(result: NominatimResult | undefined): GeocodedLocation | null {
  const latitude = Number(result?.lat);
  const longitude = Number(result?.lon);
  if (
    !result?.display_name ||
    !Number.isFinite(latitude) ||
    !Number.isFinite(longitude)
  ) {
    return null;
  }
  return { address: result.display_name, latitude, longitude };
}

export async function searchParkingAddress(query: string): Promise<GeocodedLocation> {
  const normalizedQuery = query.trim();
  if (normalizedQuery.length < 3) {
    throw new Error("Escribe una dirección de al menos 3 caracteres.");
  }

  const photonParams = new URLSearchParams({
    q: normalizedQuery,
    lang: "es",
    limit: "5",
    bbox: COLOMBIA_BOUNDS,
  });
  try {
    const photon = await fetchJson<PhotonResponse>(
      `${PHOTON_URL}/api/?${photonParams.toString()}`,
    );
    const result = photon.features?.map(fromPhoton).find(Boolean);
    if (result) return result;
  } catch {
    // Nominatim is the fallback when Photon is unavailable.
  }

  const nominatimParams = new URLSearchParams({
    format: "jsonv2",
    limit: "5",
    countrycodes: "co",
    "accept-language": "es",
    q: `${normalizedQuery}, Colombia`,
  });
  const nominatim = await fetchJson<NominatimResult[]>(
    `${NOMINATIM_URL}/search?${nominatimParams.toString()}`,
  );
  const result = nominatim.map(fromNominatim).find(Boolean);
  if (!result) {
    throw new Error("No se encontró la dirección. Ajusta la búsqueda o marca el punto en el mapa.");
  }
  return result;
}

export async function reverseGeocodeParkingAddress(
  latitude: number,
  longitude: number,
): Promise<string> {
  const photonParams = new URLSearchParams({
    lat: String(latitude),
    lon: String(longitude),
    lang: "es",
  });
  try {
    const photon = await fetchJson<PhotonResponse>(
      `${PHOTON_URL}/reverse?${photonParams.toString()}`,
    );
    const address = photon.features?.map((feature) => photonAddress(feature.properties)).find(Boolean);
    if (address) return address;
  } catch {
    // Nominatim is the fallback when Photon is unavailable.
  }

  const nominatimParams = new URLSearchParams({
    format: "jsonv2",
    lat: String(latitude),
    lon: String(longitude),
    "accept-language": "es",
  });
  const result = await fetchJson<NominatimResult>(
    `${NOMINATIM_URL}/reverse?${nominatimParams.toString()}`,
  );
  if (!result.display_name) {
    throw new Error("No se pudo obtener una dirección para el punto seleccionado.");
  }
  return result.display_name;
}

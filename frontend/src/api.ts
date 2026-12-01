// One function per back-end route. The Vite proxy forwards /api to FastAPI (see vite.config.ts).
import type {
  Climatology,
  Cropland,
  Forecast,
  Impact,
  MapResponse,
  MunicipalMap,
  MunicipalShapes,
  MapViewName,
  Options,
  Shapes,
  Simulation,
} from "./types";

// Fetch JSON. On a non-2xx response, throw an Error carrying the back end's `detail` text.
async function getJson<T>(path: string): Promise<T> {
  const response = await fetch(path);
  if (!response.ok) {
    let message = `${response.status} ${response.statusText}`;
    try {
      const body = await response.json();
      // Our routes send detail as text. FastAPI's own range checks send a list of {msg} objects.
      if (typeof body.detail === "string") message = body.detail;
      else if (Array.isArray(body.detail))
        message = body.detail
          .map((item: { msg: string }) => item.msg)
          .join("; ");
    } catch {
      // The body was not JSON (for example the back end is not running), so keep the status text.
    }
    throw new Error(message);
  }
  return response.json();
}

export const getOptions = () => getJson<Options>("/api/options");
export const getForecast = () => getJson<Forecast>("/api/forecast");
// The back end picks the mode from the year; a later year returns the historical average instead.
export const getForecastForYear = (year: number) =>
  getJson<Forecast | Climatology>(
    `/api/forecast?${new URLSearchParams({ year: String(year) })}`,
  );
// A null year is left out of the URL, so the back end gives the live forecast.
const yearParams = (year: number | null): Record<string, string> =>
  year === null ? {} : { year: String(year) };

// Kept per year, so the heatmap and DrynessMap share one request. A failed request is dropped, so the next call tries again.
const maps = new Map<number | null, Promise<MapResponse>>();
export const getMap = (year: number | null) => {
  if (!maps.has(year)) {
    maps.set(
      year,
      getJson<MapResponse>(`/api/map?${new URLSearchParams(yearParams(year))}`).catch((error) => {
        maps.delete(year);
        throw error;
      }),
    );
  }
  return maps.get(year)!;
};
export const getShapes = () => getJson<Shapes>("/api/shapes");
// Kept for the whole page load: DrynessMap restarts on every year change, and the shapes
// (about 620 KB) never change. A failed download is dropped, so the next call tries again.
let municipalShapes: Promise<MunicipalShapes> | null = null;
export const getMunicipalShapes = () => {
  municipalShapes ??= getJson<MunicipalShapes>("/api/municipal_shapes").catch(
    (error) => {
      municipalShapes = null;
      throw error;
    },
  );
  return municipalShapes;
};
// Kept for the whole page load like the municipal shapes: the mask never changes. A failed
// download is dropped, so the next call tries again.
let cropland: Promise<Cropland> | null = null;
export const getCropland = () => {
  cropland ??= getJson<Cropland>("/api/cropland").catch((error) => {
    cropland = null;
    throw error;
  });
  return cropland;
};
// URLSearchParams encodes the space in quarter labels such as "2026 Q4".
export const getMunicipalMap = (
  quarter: string,
  view: MapViewName,
  year: number | null,
) =>
  getJson<MunicipalMap>(
    `/api/municipal_map?${new URLSearchParams({ quarter, view, ...yearParams(year) })}`,
  );

// URLSearchParams encodes spaces in crop names such as "Irrigated Palay".
export const getImpact = (province: string, crop: string, year: number | null) =>
  getJson<Impact>(
    `/api/impact?${new URLSearchParams({ province, crop, ...yearParams(year) })}`,
  );

export interface SimulationInput {
  province: string;
  crop: string;
  irrigation: boolean;
  switching: boolean;
  // Left out of the URL when undefined, so the back end uses its defaults.
  pump_share?: number;
  switch_share?: number;
  irrigation_gain?: number;
  year?: number; // undefined means the live forecast
  event?: string; // a replay_events key; the back end refuses event together with year
}

export function getSimulation(input: SimulationInput) {
  const params = new URLSearchParams();
  for (const [name, value] of Object.entries(input)) {
    if (value !== undefined) params.set(name, String(value));
  }
  return getJson<Simulation>(`/api/simulate?${params}`);
}

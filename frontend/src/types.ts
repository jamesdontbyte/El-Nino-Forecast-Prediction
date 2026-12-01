// Shapes of the JSON the back end returns. Field names match the Python routes in backend/app/api/.
import type { FeatureCollection, Geometry } from "geojson";

// GET /api/options
export interface Options {
  provinces: string[];
  crops: string[];
  replay_events: { key: string; label: string }[]; // past El Nino events the simulation can replay
}

// GET /api/forecast
export type EventStatus = "El Nino" | "Neutral" | "La Nina";
export type Strength = "weak" | "moderate" | "strong";

export interface ForecastMonth {
  month: string; // "YYYY-MM"
  oni: number;
  lower: number;
  upper: number;
  observed_oni?: number | null; // hindcast only: what really happened (null if not yet observed)
}

export interface Forecast {
  event_underway: boolean;
  event_status: EventStatus[]; // one per forecast_series month
  start_month: string | null; // observed start if underway, else the predicted start, else null
  duration_months: { low: number; high: number; text: string } | null; // null when no event is underway
  duration_open_ended: boolean; // false when no event is underway
  strength: Strength | null;
  forecast_series: ForecastMonth[];
  model_used: string;
  era5_used: boolean; // false: the ERA5 file is missing, so the ONI-only model ran
  mode_label: string; // plain text shown next to the result, for example "Live forecast"
  mode?: "forecast" | "hindcast"; // the year fields are sent only when a year is asked for
  target_year?: number;
  note?: string;
}

// GET /api/forecast?year= for a year after the forecast window: a historical average, not a forecast.
export interface ClimatologyMonth {
  month: number; // 1 to 12
  mean_oni: number;
  el_nino_share: number; // 0 to 1, share of years in this status in this month
  neutral_share: number;
  la_nina_share: number;
  event_start_share: number; // share of years an El Niño event started in this month
}
export interface Climatology {
  mode: "historical_average";
  mode_label: string;
  target_year: number;
  note: string;
  model_used: string;
  climatology: ClimatologyMonth[];
}

// The climate scenario's mode (specs/connected-inputs.md). Every Layer 2 and 3 response has it.
export type Mode = "forecast" | "hindcast" | "historical_average";

// GET /api/impact
export type Colour = "green" | "yellow" | "red" | "grey";

export interface ImpactQuarter {
  quarter: string; // "2026 Q4"
  oni: number;
  oni_prev: number;
  rain_pct: number;
  // Smallest and largest rain of the rain model at the central ONI and the two band ends.
  // Null in the historical average, which has no confidence range.
  rain_low: number | null;
  rain_high: number | null;
  colour: Colour;
  enough_data: boolean;
  // The three below are null when enough_data is false.
  yield_change_pct: number | null;
  normal_yield_t_per_ha: number | null;
  predicted_yield_t_per_ha: number | null;
}

export interface Impact {
  province: string;
  crop: string;
  mode: Mode;
  mode_label: string;
  models_used: { rain: string; yield: string };
  training: Training | null; // null unless mode is "hindcast"
  quarters: ImpactQuarter[];
}

// GET /api/map
export type MapViewName =
  | "prediction"
  | "normal"
  | "el_nino_2015_16"
  | "el_nino_2023_24";

export interface MapShape {
  map_psgc: string; // 10-digit code, matches the shapes from /api/shapes
  province: string | null; // null for NCR, City of Isabela and the Special Geographic Area
  rain_pct: number | null;
  colour: Colour;
}

export interface MapQuarter {
  quarter: string;
  oni: number;
  oni_prev: number;
  // year is null when no past year fits this quarter (for example el_nino_2023_24 in a Q2).
  views: Record<MapViewName, { year: number | null; shapes: MapShape[] }>;
}

export interface MapResponse {
  mode: Mode;
  mode_label: string;
  quarters: MapQuarter[];
}

// GET /api/shapes
export type Shapes = FeatureCollection<
  Geometry,
  { map_psgc: string; name: string }
>;

// GET /api/municipal_shapes
export type MunicipalShapes = FeatureCollection<
  Geometry,
  { adm3_psgc: string; name: string; map_psgc: string }
>;

// GET /api/cropland: one feature per municipality with farmland (MultiPolygon of rectangles)
export type Cropland = FeatureCollection<Geometry, { adm3_psgc: string }>;

// GET /api/municipal_map
export interface MunicipalRow {
  adm3_psgc: string; // 10-digit code, matches the shapes from /api/municipal_shapes
  map_psgc: string; // the province shape it belongs to
  province: string | null; // null for the no-crop areas
  // Observed views: null for Kalayaan (no rainfall data). Prediction view: the province's value,
  // null for the 9 municipalities with no CHIRPS province.
  rain_pct: number | null;
  colour: Colour;
}

export interface MunicipalMap {
  quarter: string;
  view: MapViewName;
  year: number | null;
  mode: Mode;
  mode_label: string;
  municipalities: MunicipalRow[];
}

// GET /api/simulate
export interface SimulationGroup {
  group: string;
  farmers: number;
  yield_change_pct: number;
  yield_t_per_ha: number | null;
}

export interface SimulationOutcome {
  avg_yield_change_pct: number;
  groups: SimulationGroup[];
}

export interface SimulationQuarter {
  quarter: string;
  rain_pct: number;
  colour: Colour;
  enough_data: boolean;
  // without and with are null when enough_data is false.
  without: SimulationOutcome | null;
  with: (SimulationOutcome & { pumps_given: number; switched: number }) | null;
  notes: string[];
}

export interface Simulation {
  province: string;
  crop: string;
  mode: Mode | "replay";
  mode_label: string;
  event: string | null; // the replayed event's label, null in forecast mode
  replay_note: string | null; // null in forecast mode
  training: Training | null; // null unless mode is "hindcast"
  policies: { irrigation: boolean; switching: boolean };
  farmers: number;
  seed: number;
  irrigated_share: number | null; // only set for the crop "Palay"
  pump_share: number;
  switch_share: number;
  irrigation_gain: number;
  quarters: SimulationQuarter[];
  assumptions: { name: string; value: number; note: string }[];
  disclaimer: string;
}

// The years the hindcast's own Layer 2 models were trained on (specs/honest-hindcast.md).
export interface Training {
  trained_up_to: number;
  rain_years: string; // for example "1981 to 2014"
  yield_years: string;
  yield_training_years: number;
}

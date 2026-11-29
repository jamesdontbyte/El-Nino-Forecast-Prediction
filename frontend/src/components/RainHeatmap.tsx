import { colourInfo } from "@/colours";
import type { Colour, MapResponse, MapViewName } from "@/types";
import type { FetchState } from "@/useKeyedFetch";
import { ChartCard } from "./ChartCard";

const pastViews: MapViewName[] = ["el_nino_2015_16", "el_nino_2023_24"];

// Rows of the grid: each map view. Columns: each quarter from /api/map. Cells: the chosen province's rain.
function RainHeatmap({ map, province }: { map: FetchState<MapResponse>; province: string }) {
  const data = map.data;
  const rowNames: Record<MapViewName, string> = {
    prediction: data?.mode === "historical_average" ? "El Niño average" : "Prediction",
    normal: "Normal year",
    el_nino_2015_16: "El Niño 2015-16",
    el_nino_2023_24: "El Niño 2023-24",
  };

  return (
    <ChartCard
      title="Rainfall by view and quarter"
      description={data && `${province || "Province"}, rainfall as a share of normal. ${data.mode_label}.`}
      loading={map.loading}
      error={map.error}
      errorPrefix="Could not load the map data"
      empty={province === "" ? "Choose a province and crop." : undefined}
      skeletonClassName="h-48"
    >
      {data && (
        // Scrolls sideways on its own on a phone, so the page does not.
        <div className="overflow-x-auto">
          <table className="w-full min-w-md border-separate border-spacing-1 text-sm">
            <thead>
              <tr>
                <th className="text-left font-normal text-muted-foreground" scope="col"><span className="sr-only">View</span></th>
                {data.quarters.map((quarter) => (
                  <th key={quarter.quarter} scope="col" className="font-normal text-muted-foreground">{quarter.quarter}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {(Object.keys(rowNames) as MapViewName[]).map((view) => (
                <tr key={view}>
                  <th scope="row" className="pr-2 text-left font-medium whitespace-nowrap">{rowNames[view]}</th>
                  {data.quarters.map((quarter) => {
                    const viewData = quarter.views[view];
                    // The /api/map province name is null for the no-crop shapes, so they never match a chosen province.
                    const shape = viewData.shapes.find((item) => item.province === province);
                    const observed = data.mode === "hindcast" && pastViews.includes(view) ? ", observed" : "";
                    return (
                      <td key={quarter.quarter} className="p-0">
                        <Cell
                          colour={shape && viewData.year !== null ? shape.colour : null}
                          rain={shape && viewData.year !== null ? shape.rain_pct : null}
                          // A past event has no year for some quarters, so that cell has no data.
                          note={viewData.year === null ? "no data for this quarter" : view === "prediction" ? "" : `${viewData.year}${observed}`}
                        />
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <div className="flex flex-wrap gap-2">
        {(Object.keys(colourInfo) as Colour[]).map((colour) => (
          <span key={colour} className="flex items-center gap-1.5 rounded-lg bg-background px-2 py-1 text-xs">
            <span className="inline-block size-2.5 rounded-full" style={{ backgroundColor: colourInfo[colour].hex }} />
            {colourInfo[colour].label}
          </span>
        ))}
      </div>
    </ChartCard>
  );
}

// The value is always printed, so colour is never the only cue.
function Cell({ colour, rain, note }: { colour: Colour | null; rain: number | null; note: string }) {
  const dark = colour === "red"; // white text reads better on the red cell
  return (
    <div
      className={`rounded-lg px-2 py-2 text-center ${colour ? "" : "bg-background text-muted-foreground"} ${dark ? "text-white" : colour ? "text-gray-900" : ""}`}
      style={colour ? { backgroundColor: colourInfo[colour].hex } : undefined}
    >
      <div className="font-semibold tabular-nums">{rain === null ? "No data" : `${Math.round(rain)}%`}</div>
      {note && <div className="text-[11px] opacity-80">{note}</div>}
    </div>
  );
}

export default RainHeatmap;

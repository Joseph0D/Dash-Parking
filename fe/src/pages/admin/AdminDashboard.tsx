/** AdminDashboard.tsx — panel "/admin" (adaptado de apartados/admin.html), con tabs. */
import { useCallback, useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import * as staffApi from "../../api/staff";
import type { StaffParkingLot } from "../../api/types";
import { getErrorMessage } from "../../api/errors";
import { useAuth } from "../../context/AuthContext";
import { EntryExitPanel } from "./EntryExitPanel";
import { QrValidationPanel } from "./QrValidationPanel";
import { RatesPanel } from "./RatesPanel";
import { FilterableDashboardPanel } from "./FilterableDashboardPanel";
import { OccupancyOverview } from "./OccupancyOverview";
import "./AdminDashboard.css";

type Tab = "occupancy" | "entry-exit" | "qr" | "rates" | "dashboard";

export function AdminDashboard() {
  const { user } = useAuth();
  const [searchParams, setSearchParams] = useSearchParams();
  const [parkingLots, setParkingLots] = useState<StaffParkingLot[]>([]);
  const [parkingLotId, setParkingLotId] = useState("");
  const [error, setError] = useState<string | null>(null);
  const requestedTab = searchParams.get("tab");
  const validTabs: Tab[] = user?.role === "admin"
    ? ["occupancy", "entry-exit", "qr", "rates", "dashboard"]
    : ["occupancy", "entry-exit", "qr", "dashboard"];
  const tab = validTabs.find((candidate) => candidate === requestedTab) ?? "occupancy";
  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => {
    staffApi.listAssignedParkingLots()
      .then((lots) => {
        setParkingLots(lots);
        setParkingLotId((selected) => lots.some((lot) => lot.id === selected)
          ? selected
          : lots[0]?.id ?? "");
      })
      .catch((cause) => setError(getErrorMessage(cause)));
  }, []);

  const handleChange = useCallback(() => setRefreshKey((k) => k + 1), []);
  function selectTab(nextTab: Tab) {
    setSearchParams({ tab: nextTab }, { replace: true });
  }

  return (
    <div className="admin-dashboard">
      <h1>Panel de administración</h1>
      {error && <p className="form-error" role="alert">{error}</p>}
      {parkingLots.length === 0 ? (
        <p>No tienes parqueaderos asignados. Solicita al dueño que te asigne uno.</p>
      ) : (
        <>
          <div className="form-field">
            <label htmlFor="admin-parking-lot">Parqueadero</label>
            <select
              id="admin-parking-lot"
              value={parkingLotId}
              onChange={(event) => setParkingLotId(event.target.value)}
            >
              {parkingLots.map((lot) => (
                <option key={lot.id} value={lot.id}>{lot.name}</option>
              ))}
            </select>
          </div>

      <div className="tabs">
        <button className={`tab-btn ${tab === "occupancy" ? "active" : ""}`} onClick={() => selectTab("occupancy")}>
          Ocupación
        </button>
        <button className={`tab-btn ${tab === "entry-exit" ? "active" : ""}`} onClick={() => selectTab("entry-exit")}>
          Entrada / Salida
        </button>
        <button className={`tab-btn ${tab === "qr" ? "active" : ""}`} onClick={() => selectTab("qr")}>
          Validar QR
        </button>
        {user?.role === "admin" && (
          <button className={`tab-btn ${tab === "rates" ? "active" : ""}`} onClick={() => selectTab("rates")}>
            Tarifas
          </button>
        )}
        <button className={`tab-btn ${tab === "dashboard" ? "active" : ""}`} onClick={() => selectTab("dashboard")}>
          Dashboard
        </button>
      </div>

      {parkingLotId && tab === "occupancy" && <OccupancyOverview key={`${parkingLotId}-${refreshKey}`} parkingLotId={parkingLotId} />}
      {parkingLotId && tab === "entry-exit" && <EntryExitPanel key={parkingLotId} parkingLotId={parkingLotId} onChange={handleChange} />}
      {parkingLotId && tab === "qr" && <QrValidationPanel key={parkingLotId} parkingLotId={parkingLotId} onChange={handleChange} />}
      {parkingLotId && tab === "rates" && user?.role === "admin" && <RatesPanel key={parkingLotId} parkingLotId={parkingLotId} />}
      {parkingLotId && tab === "dashboard" && <FilterableDashboardPanel key={parkingLotId} parkingLotId={parkingLotId} />}
        </>
      )}
    </div>
  );
}

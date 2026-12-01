import { useCallback, useEffect, useState } from "react";
import * as staffApi from "../../api/staff";
import type { StaffParkingRate } from "../../api/types";
import { useToast } from "../../context/ToastContext";
import { getErrorMessage } from "../../api/errors";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";

type RateDraft = {
  price_per_minute: string;
  price_per_day: string;
  price_per_month: string;
};

export function RatesPanel({ parkingLotId }: { parkingLotId: string }) {
  const toast = useToast();
  const [rates, setRates] = useState<StaffParkingRate[]>([]);
  const [drafts, setDrafts] = useState<Record<string, RateDraft>>({});
  const [saving, setSaving] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    const list = await staffApi.listParkingRates(parkingLotId);
    setRates(list);
    setDrafts(Object.fromEntries(list.map((rate) => [
      rate.vehicle_category_id,
      {
        price_per_minute: rate.price_per_minute ?? "",
        price_per_day: rate.price_per_day ?? "",
        price_per_month: rate.price_per_month ?? "",
      },
    ])));
  }, [parkingLotId]);

  useEffect(() => {
    load().catch((cause) => setError(getErrorMessage(cause)));
  }, [load]);

  async function handleSave(rate: StaffParkingRate) {
    const draft = drafts[rate.vehicle_category_id];
    const minute = Number(draft.price_per_minute);
    const day = draft.price_per_day ? Number(draft.price_per_day) : null;
    const month = draft.price_per_month ? Number(draft.price_per_month) : null;
    if (!Number.isFinite(minute) || minute <= 0
      || (day !== null && (!Number.isFinite(day) || day <= 0))
      || (month !== null && (!Number.isFinite(month) || month <= 0))) {
      toast.error("Las tarifas deben ser valores mayores a cero; día y mes pueden quedar vacíos.");
      return;
    }

    setSaving(rate.vehicle_category_id);
    setError(null);
    try {
      await staffApi.updateParkingRate(parkingLotId, rate.vehicle_category_id, {
        price_per_minute: String(minute),
        price_per_day: day === null ? null : String(day),
        price_per_month: month === null ? null : String(month),
      });
      toast.success(`Tarifa de ${rate.name} actualizada`);
      await load();
    } catch (cause) {
      toast.error(getErrorMessage(cause));
    } finally {
      setSaving(null);
    }
  }

  return (
    <Card>
      <h3 style={{ marginBottom: "1rem" }}>Tarifas del parqueadero seleccionado</h3>
      {error && <p className="form-error" role="alert">{error}</p>}
      <div style={{ display: "grid", gap: "0.9rem" }}>
        {rates.map((rate) => {
          const draft = drafts[rate.vehicle_category_id];
          if (!draft) return null;
          return (
            <fieldset key={rate.vehicle_category_id} className="owner-inventory-item">
              <legend>{rate.name}</legend>
              <div className="owner-fields-grid">
                {([
                  ["price_per_minute", "Por minuto (COP)", true],
                  ["price_per_day", "Por día (opcional)", false],
                  ["price_per_month", "Por mes (opcional)", false],
                ] as const).map(([field, label, required]) => (
                  <label key={field}>
                    {label}
                    <input
                      type="number"
                      min="0.01"
                      step="0.01"
                      required={required}
                      value={draft[field]}
                      onChange={(event) => setDrafts((current) => ({
                        ...current,
                        [rate.vehicle_category_id]: {
                          ...draft,
                          [field]: event.target.value,
                        },
                      }))}
                    />
                  </label>
                ))}
              </div>
              <Button
                type="button"
                variant="secondary"
                onClick={() => handleSave(rate)}
                loading={saving === rate.vehicle_category_id}
              >
                Guardar {rate.name}
              </Button>
            </fieldset>
          );
        })}
        {rates.length === 0 && <p>No hay categorías activas para configurar.</p>}
      </div>
    </Card>
  );
}

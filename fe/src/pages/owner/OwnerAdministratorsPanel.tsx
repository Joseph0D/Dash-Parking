import { useEffect, useState, type FormEvent } from "react";
import * as ownerApi from "../../api/owner";
import * as administratorsApi from "../../api/ownerAdministrators";
import type { OwnerParkingLot, ParkingAdministrator } from "../../api/types";
import { getErrorMessage } from "../../api/errors";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";

export function OwnerAdministratorsPanel() {
  const [lots, setLots] = useState<OwnerParkingLot[]>([]);
  const [administrators, setAdministrators] = useState<ParkingAdministrator[]>([]);
  const [name, setName] = useState("");
  const [surname, setSurname] = useState("");
  const [email, setEmail] = useState("");
  const [selectedLots, setSelectedLots] = useState<string[]>([]);
  const [created, setCreated] = useState<ParkingAdministrator | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  async function load() {
    const [ownerLots, members] = await Promise.all([
      ownerApi.listParkingLots(),
      administratorsApi.listAdministrators(),
    ]);
    setLots(ownerLots);
    setAdministrators(members);
  }

  useEffect(() => {
    load().catch((cause) => setError(getErrorMessage(cause)));
  }, []);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setError(null);
    setCreated(null);
    if (selectedLots.length === 0) {
      setError("Selecciona al menos un parqueadero.");
      return;
    }
    setSaving(true);
    try {
      const account = await administratorsApi.createAdministrator({
        name,
        surname,
        email,
        parking_lot_ids: selectedLots,
      });
      setCreated(account);
      setName("");
      setSurname("");
      setEmail("");
      setSelectedLots([]);
      await load();
    } catch (cause) {
      setError(getErrorMessage(cause));
    } finally {
      setSaving(false);
    }
  }

  async function removeAccess(administratorId: string, lotId: string) {
    setError(null);
    try {
      await administratorsApi.removeAdministratorAccess(administratorId, lotId);
      await load();
    } catch (cause) {
      setError(getErrorMessage(cause));
    }
  }

  return (
    <main className="owner-dashboard">
      <header className="owner-page-heading">
        <div>
          <p className="owner-eyebrow">Acceso del personal</p>
          <h1>Administradores</h1>
          <p>Cada administrador solo podrá operar los parqueaderos que le asignes.</p>
        </div>
      </header>
      {error && <p className="owner-error" role="alert">{error}</p>}
      {created && (
        <Card>
          <strong>Cuenta creada para {created.user.email}</strong>
          <p>Entrega esta contraseña temporal; solo se mostrará ahora.</p>
          <code>{created.temporary_password}</code>
        </Card>
      )}
      <Card className="owner-form-card">
        <form className="owner-form" onSubmit={submit}>
          <h2>Crear administrador</h2>
          <div className="owner-fields-grid">
            <label>Nombres<input required minLength={2} maxLength={120} value={name} onChange={(event) => setName(event.target.value)} /></label>
            <label>Apellidos<input required minLength={2} maxLength={120} value={surname} onChange={(event) => setSurname(event.target.value)} /></label>
            <label>Correo electrónico<input type="email" required value={email} onChange={(event) => setEmail(event.target.value)} /></label>
          </div>
          <fieldset>
            <legend>Parqueaderos asignados</legend>
            {lots.length === 0 ? <p>Crea primero un parqueadero para asignar personal.</p> : lots.map((lot) => (
              <label className="owner-check" key={lot.id}>
                <input
                  type="checkbox"
                  checked={selectedLots.includes(lot.id)}
                  onChange={(event) => setSelectedLots((current) =>
                    event.target.checked
                      ? [...current, lot.id]
                      : current.filter((id) => id !== lot.id),
                  )}
                />
                {lot.name}
              </label>
            ))}
          </fieldset>
          <Button type="submit" loading={saving} disabled={lots.length === 0}>Crear administrador</Button>
        </form>
      </Card>
      <section className="owner-configuration">
        <h2>Administradores actuales</h2>
        {administrators.length === 0 ? <p>No has creado administradores.</p> : administrators.map((admin) => (
          <Card key={admin.user.id}>
            <h3>{admin.user.name} {admin.user.surname}</h3>
            <p>{admin.user.email}</p>
            {admin.parking_lots.map((lot) => (
              <div className="inline-form" key={lot.id}>
                <span>{lot.name}</span>
                <Button
                  type="button"
                  variant="secondary"
                  onClick={() => removeAccess(admin.user.id, lot.id)}
                >
                  Retirar acceso
                </Button>
              </div>
            ))}
          </Card>
        ))}
      </section>
    </main>
  );
}

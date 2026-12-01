import { useCallback, useEffect, useMemo, useState, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import * as platformApi from "../api/platform";
import type {
  PlatformClient,
  PlatformOwner,
  PlatformParkingLot,
} from "../api/types";
import { getErrorMessage } from "../api/errors";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";
import { useAuth } from "../context/AuthContext";
import "./PlatformDashboard.css";

type PlatformSection = "owners" | "parkingLots" | "clients";

interface OwnerCardProps {
  owner: PlatformOwner;
  busy: boolean;
  onSave: (
    ownerId: string,
    payload: platformApi.UpdateOwnerPayload,
  ) => Promise<boolean>;
  onToggle: (owner: PlatformOwner) => Promise<void>;
}

function OwnerCard({ owner, busy, onSave, onToggle }: OwnerCardProps) {
  const [editing, setEditing] = useState(false);
  const [name, setName] = useState(owner.name);
  const [surname, setSurname] = useState(owner.surname ?? "");
  const [email, setEmail] = useState(owner.email);

  useEffect(() => {
    setName(owner.name);
    setSurname(owner.surname ?? "");
    setEmail(owner.email);
  }, [owner.name, owner.surname, owner.email]);

  async function submit(event: FormEvent) {
    event.preventDefault();
    const saved = await onSave(owner.id, {
      name,
      surname: surname.trim() || null,
      email,
      is_active: owner.is_active,
    });
    if (saved) setEditing(false);
  }

  return (
    <Card className="platform-record-card">
      <div className="platform-record-heading">
        <div className="platform-record-main">
          <p className="platform-record-kind">Dueño de parqueadero</p>
          <h3>{owner.name} {owner.surname}</h3>
          <p className="platform-record-secondary">{owner.email}</p>
        </div>
        <div className="platform-record-actions">
          <span className={`platform-status ${owner.is_active ? "is-active" : "is-inactive"}`}>
            {owner.is_active ? "Activo" : "Inactivo"}
          </span>
          <Button
            type="button"
            variant={owner.is_active ? "danger" : "secondary"}
            disabled={busy}
            onClick={() => void onToggle(owner)}
          >
            {owner.is_active ? "Desactivar cuenta" : "Activar cuenta"}
          </Button>
          <Button
            type="button"
            variant="ghost"
            aria-expanded={editing}
            onClick={() => setEditing((current) => !current)}
          >
            {editing ? "Cerrar edición" : "Editar datos"}
          </Button>
        </div>
      </div>
      <div className="platform-record-meta">
        <span>{owner.parking_lot_count} parqueadero{owner.parking_lot_count === 1 ? "" : "s"}</span>
        <span>{owner.is_active ? "Puede iniciar sesión" : "Inicio de sesión bloqueado"}</span>
      </div>
      {editing && (
        <form className="platform-edit-form" onSubmit={submit}>
          <div className="platform-fields-grid">
            <label>
              Nombres
              <input
                autoComplete="given-name"
                required
                minLength={2}
                maxLength={120}
                value={name}
                onChange={(event) => setName(event.target.value)}
              />
            </label>
            <label>
              Apellidos
              <input
                autoComplete="family-name"
                maxLength={120}
                value={surname}
                onChange={(event) => setSurname(event.target.value)}
              />
            </label>
            <label className="platform-field-wide">
              Correo electrónico
              <input
                autoComplete="email"
                type="email"
                required
                value={email}
                onChange={(event) => setEmail(event.target.value)}
              />
            </label>
          </div>
          <div className="platform-form-actions">
            <Button type="submit" loading={busy}>Guardar cambios</Button>
            <Button type="button" variant="ghost" onClick={() => setEditing(false)}>
              Cancelar
            </Button>
          </div>
        </form>
      )}
    </Card>
  );
}

interface ClientCardProps {
  client: PlatformClient;
  busy: boolean;
  onSave: (
    clientId: string,
    payload: platformApi.UpdatePlatformClientPayload,
  ) => Promise<boolean>;
  onToggle: (client: PlatformClient) => Promise<void>;
}

function ClientCard({ client, busy, onSave, onToggle }: ClientCardProps) {
  const [editing, setEditing] = useState(false);
  const [name, setName] = useState(client.name);
  const [surname, setSurname] = useState(client.surname ?? "");
  const [documentType, setDocumentType] = useState(client.document_type ?? "");
  const [documentNumber, setDocumentNumber] = useState(client.document_number ?? "");
  const [phone, setPhone] = useState(client.phone ?? "");
  const [email, setEmail] = useState(client.email);

  useEffect(() => {
    setName(client.name);
    setSurname(client.surname ?? "");
    setDocumentType(client.document_type ?? "");
    setDocumentNumber(client.document_number ?? "");
    setPhone(client.phone ?? "");
    setEmail(client.email);
  }, [
    client.name,
    client.surname,
    client.document_type,
    client.document_number,
    client.phone,
    client.email,
  ]);

  async function submit(event: FormEvent) {
    event.preventDefault();
    const saved = await onSave(client.id, {
      name,
      surname: surname.trim() || null,
      document_type: documentType.trim() || null,
      document_number: documentNumber.trim() || null,
      phone: phone.trim() || null,
      email,
      is_active: client.is_active,
    });
    if (saved) setEditing(false);
  }

  return (
    <Card className="platform-record-card">
      <div className="platform-record-heading">
        <div className="platform-record-main">
          <p className="platform-record-kind">Cliente registrado</p>
          <h3>{client.name} {client.surname}</h3>
          <p className="platform-record-secondary">{client.email}</p>
        </div>
        <div className="platform-record-actions">
          <span className={`platform-status ${client.is_active ? "is-active" : "is-inactive"}`}>
            {client.is_active ? "Activo" : "Inactivo"}
          </span>
          <Button
            type="button"
            variant={client.is_active ? "danger" : "secondary"}
            disabled={busy}
            onClick={() => void onToggle(client)}
          >
            {client.is_active ? "Desactivar cuenta" : "Reactivar cuenta"}
          </Button>
          <Button
            type="button"
            variant="ghost"
            aria-expanded={editing}
            onClick={() => setEditing((current) => !current)}
          >
            {editing ? "Cerrar edición" : "Editar datos"}
          </Button>
        </div>
      </div>
      <div className="platform-record-meta">
        {client.document_type && (
          <span>{client.document_type}: {client.document_number ?? "Sin número"}</span>
        )}
        {client.phone && <span>Tel. {client.phone}</span>}
        <span>
          Registrado: {new Intl.DateTimeFormat("es-CO", { dateStyle: "medium" })
            .format(new Date(client.created_at))}
        </span>
        <span>{client.is_active ? "Puede iniciar sesión" : "Inicio de sesión bloqueado"}</span>
      </div>
      {editing && (
        <form className="platform-edit-form" onSubmit={submit}>
          <div className="platform-fields-grid">
            <label>
              Nombres
              <input
                autoComplete="given-name"
                required
                minLength={2}
                maxLength={120}
                value={name}
                onChange={(event) => setName(event.target.value)}
              />
            </label>
            <label>
              Apellidos
              <input
                autoComplete="family-name"
                maxLength={120}
                value={surname}
                onChange={(event) => setSurname(event.target.value)}
              />
            </label>
            <label>
              Tipo de documento
              <input
                maxLength={30}
                value={documentType}
                onChange={(event) => setDocumentType(event.target.value)}
              />
            </label>
            <label>
              Número de documento
              <input
                maxLength={30}
                value={documentNumber}
                onChange={(event) => setDocumentNumber(event.target.value)}
              />
            </label>
            <label>
              Teléfono
              <input
                autoComplete="tel"
                type="tel"
                maxLength={30}
                value={phone}
                onChange={(event) => setPhone(event.target.value)}
              />
            </label>
            <label>
              Correo electrónico
              <input
                autoComplete="email"
                type="email"
                required
                value={email}
                onChange={(event) => setEmail(event.target.value)}
              />
            </label>
          </div>
          <div className="platform-form-actions">
            <Button type="submit" loading={busy}>Guardar cambios</Button>
            <Button type="button" variant="ghost" onClick={() => setEditing(false)}>
              Cancelar
            </Button>
          </div>
        </form>
      )}
    </Card>
  );
}

interface ParkingLotCardProps {
  lot: PlatformParkingLot;
  busy: boolean;
  onSave: (
    lotId: string,
    payload: platformApi.UpdatePlatformParkingLotPayload,
  ) => Promise<boolean>;
  onToggle: (lot: PlatformParkingLot) => Promise<void>;
}

function ParkingLotCard({ lot, busy, onSave, onToggle }: ParkingLotCardProps) {
  const [editing, setEditing] = useState(false);
  const [name, setName] = useState(lot.name);
  const [identification, setIdentification] = useState(lot.identification);
  const [address, setAddress] = useState(lot.address);
  const [phone, setPhone] = useState(lot.phone ?? "");
  const [latitude, setLatitude] = useState(lot.latitude?.toString() ?? "");
  const [longitude, setLongitude] = useState(lot.longitude?.toString() ?? "");

  useEffect(() => {
    setName(lot.name);
    setIdentification(lot.identification);
    setAddress(lot.address);
    setPhone(lot.phone ?? "");
    setLatitude(lot.latitude?.toString() ?? "");
    setLongitude(lot.longitude?.toString() ?? "");
  }, [
    lot.name,
    lot.identification,
    lot.address,
    lot.phone,
    lot.latitude,
    lot.longitude,
  ]);

  async function submit(event: FormEvent) {
    event.preventDefault();
    const saved = await onSave(lot.id, {
      name,
      identification,
      address,
      phone,
      latitude: latitude.trim() ? Number(latitude) : null,
      longitude: longitude.trim() ? Number(longitude) : null,
      is_active: lot.is_active,
    });
    if (saved) setEditing(false);
  }

  return (
    <Card className="platform-record-card">
      <div className="platform-record-heading">
        <div className="platform-record-main">
          <p className="platform-record-kind">Parqueadero · {lot.identification}</p>
          <h3>{lot.name}</h3>
          <p className="platform-record-secondary">{lot.address}</p>
        </div>
        <div className="platform-record-actions">
          <span className={`platform-status ${lot.is_active ? "is-active" : "is-inactive"}`}>
            {lot.is_active ? "Activo" : "Inactivo"}
          </span>
          <Button
            type="button"
            variant={lot.is_active ? "danger" : "secondary"}
            disabled={busy}
            onClick={() => void onToggle(lot)}
          >
            {lot.is_active ? "Desactivar parqueadero" : "Activar parqueadero"}
          </Button>
          <Button
            type="button"
            variant="ghost"
            aria-expanded={editing}
            onClick={() => setEditing((current) => !current)}
          >
            {editing ? "Cerrar edición" : "Editar datos"}
          </Button>
        </div>
      </div>
      <div className="platform-record-meta">
        <span>
          Titular: {lot.owner_name ? `${lot.owner_name} · ${lot.owner_email}` : "Sin dueño asociado"}
        </span>
        <span>{lot.total_capacity} espacios</span>
        {lot.phone && <span>Tel. {lot.phone}</span>}
      </div>
      {editing && (
        <form className="platform-edit-form" onSubmit={submit}>
          <div className="platform-fields-grid">
            <label>
              Nombre del parqueadero
              <input
                required
                minLength={2}
                maxLength={100}
                value={name}
                onChange={(event) => setName(event.target.value)}
              />
            </label>
            <label>
              NIT o identificación
              <input
                required
                maxLength={40}
                value={identification}
                onChange={(event) => setIdentification(event.target.value)}
              />
            </label>
            <label className="platform-field-wide">
              Dirección
              <input
                required
                minLength={3}
                maxLength={255}
                value={address}
                onChange={(event) => setAddress(event.target.value)}
              />
            </label>
            <label>
              Teléfono
              <input
                type="tel"
                maxLength={30}
                value={phone}
                onChange={(event) => setPhone(event.target.value)}
              />
            </label>
            <label>
              Latitud (opcional)
              <input
                type="number"
                step="any"
                min="-90"
                max="90"
                value={latitude}
                onChange={(event) => setLatitude(event.target.value)}
              />
            </label>
            <label>
              Longitud (opcional)
              <input
                type="number"
                step="any"
                min="-180"
                max="180"
                value={longitude}
                onChange={(event) => setLongitude(event.target.value)}
              />
            </label>
          </div>
          <p className="platform-form-note">
            El titular y la configuración de horarios, espacios y tarifas se administran por separado.
          </p>
          <div className="platform-form-actions">
            <Button type="submit" loading={busy}>Guardar cambios</Button>
            <Button type="button" variant="ghost" onClick={() => setEditing(false)}>
              Cancelar
            </Button>
          </div>
        </form>
      )}
    </Card>
  );
}

export function PlatformDashboard() {
  const { logout } = useAuth();
  const navigate = useNavigate();
  const [name, setName] = useState("");
  const [surname, setSurname] = useState("");
  const [email, setEmail] = useState("");
  const [created, setCreated] = useState<Awaited<ReturnType<typeof platformApi.createOwner>> | null>(null);
  const [owners, setOwners] = useState<PlatformOwner[]>([]);
  const [parkingLots, setParkingLots] = useState<PlatformParkingLot[]>([]);
  const [clients, setClients] = useState<PlatformClient[]>([]);
  const [section, setSection] = useState<PlatformSection>("owners");
  const [search, setSearch] = useState("");
  const [showCreateForm, setShowCreateForm] = useState(false);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [creating, setCreating] = useState(false);
  const [busyKey, setBusyKey] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    setLoadError(null);
    try {
      const [ownerData, lotData, clientData] = await Promise.all([
        platformApi.listOwners(),
        platformApi.listParkingLots(),
        platformApi.listClients(),
      ]);
      setOwners(ownerData);
      setParkingLots(lotData);
      setClients(clientData);
    } catch (cause) {
      setLoadError(getErrorMessage(cause));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const activeOwners = owners.filter((owner) => owner.is_active).length;
  const activeLots = parkingLots.filter((lot) => lot.is_active).length;
  const activeClients = clients.filter((client) => client.is_active).length;
  const normalizedSearch = search.trim().toLocaleLowerCase();
  const visibleOwners = useMemo(
    () => owners.filter((owner) =>
      `${owner.name} ${owner.surname ?? ""} ${owner.email}`
        .toLocaleLowerCase()
        .includes(normalizedSearch)
    ),
    [owners, normalizedSearch],
  );
  const visibleLots = useMemo(
    () => parkingLots.filter((lot) =>
      `${lot.name} ${lot.identification} ${lot.address} ${lot.owner_name ?? ""} ${lot.owner_email ?? ""}`
        .toLocaleLowerCase()
        .includes(normalizedSearch)
    ),
    [parkingLots, normalizedSearch],
  );
  const visibleClients = useMemo(
    () => clients.filter((client) => (
      `${client.name} ${client.surname ?? ""} ${client.email} ${client.document_type ?? ""} `
      + `${client.document_number ?? ""} ${client.phone ?? ""}`
    ).toLocaleLowerCase().includes(normalizedSearch)),
    [clients, normalizedSearch],
  );

  function handleLogout() {
    logout();
    navigate("/", { replace: true });
  }

  function handleHome() {
    navigate("/", { replace: true });
  }

  async function submit(event: FormEvent) {
    event.preventDefault();
    setActionError(null);
    setNotice(null);
    setCreated(null);
    setCreating(true);
    try {
      const account = await platformApi.createOwner({ name, surname, email });
      setCreated(account);
      setName("");
      setSurname("");
      setEmail("");
      setNotice("La cuenta de dueño se creó correctamente.");
      await loadData();
    } catch (cause) {
      setActionError(getErrorMessage(cause));
    } finally {
      setCreating(false);
    }
  }

  async function saveOwner(
    ownerId: string,
    payload: platformApi.UpdateOwnerPayload,
  ): Promise<boolean> {
    setActionError(null);
    setNotice(null);
    setBusyKey(`owner:${ownerId}`);
    try {
      const updated = await platformApi.updateOwner(ownerId, payload);
      setOwners((current) => current.map((owner) => owner.id === ownerId ? updated : owner));
      setNotice("Los datos de la cuenta se actualizaron.");
      return true;
    } catch (cause) {
      setActionError(getErrorMessage(cause));
      return false;
    } finally {
      setBusyKey(null);
    }
  }

  async function saveClient(
    clientId: string,
    payload: platformApi.UpdatePlatformClientPayload,
  ): Promise<boolean> {
    setActionError(null);
    setNotice(null);
    setBusyKey(`client:${clientId}`);
    try {
      const updated = await platformApi.updateClient(clientId, payload);
      setClients((current) => current.map((client) => client.id === clientId ? updated : client));
      setNotice("Los datos del cliente se actualizaron.");
      return true;
    } catch (cause) {
      setActionError(getErrorMessage(cause));
      return false;
    } finally {
      setBusyKey(null);
    }
  }

  async function toggleClient(client: PlatformClient) {
    const nextActive = !client.is_active;
    if (
      client.is_active
      && !window.confirm(
        `¿Desactivar la cuenta de ${client.name} ${client.surname ?? ""}? `
        + "No podrá iniciar sesión. Sus vehículos, reservas e historial se conservan; "
        + "puedes reactivarla después.",
      )
    ) return;
    await saveClient(client.id, {
      name: client.name,
      surname: client.surname,
      document_type: client.document_type,
      document_number: client.document_number,
      phone: client.phone,
      email: client.email,
      is_active: nextActive,
    });
  }

  async function toggleOwner(owner: PlatformOwner) {
    const nextActive = !owner.is_active;
    if (
      owner.is_active
      && !window.confirm(
        `¿Desactivar la cuenta de ${owner.name} ${owner.surname ?? ""}? `
        + "No podrá iniciar sesión; el estado de sus parqueaderos no cambiará.",
      )
    ) return;
    await saveOwner(owner.id, {
      name: owner.name,
      surname: owner.surname,
      email: owner.email,
      is_active: nextActive,
    });
  }

  async function saveParkingLot(
    lotId: string,
    payload: platformApi.UpdatePlatformParkingLotPayload,
  ): Promise<boolean> {
    setActionError(null);
    setNotice(null);
    setBusyKey(`lot:${lotId}`);
    try {
      const updated = await platformApi.updateParkingLot(lotId, payload);
      setParkingLots((current) => current.map((lot) => lot.id === lotId ? updated : lot));
      setNotice("Los datos del parqueadero se actualizaron.");
      return true;
    } catch (cause) {
      setActionError(getErrorMessage(cause));
      return false;
    } finally {
      setBusyKey(null);
    }
  }

  async function toggleParkingLot(lot: PlatformParkingLot) {
    const nextActive = !lot.is_active;
    if (
      lot.is_active
      && !window.confirm(
        `¿Desactivar "${lot.name}"? Dejará de aparecer en disponibilidad y no aceptará reservas nuevas. `
        + "No se eliminarán sus datos.",
      )
    ) return;
    await saveParkingLot(lot.id, {
      name: lot.name,
      identification: lot.identification,
      address: lot.address,
      phone: lot.phone,
      latitude: lot.latitude,
      longitude: lot.longitude,
      is_active: nextActive,
    });
  }

  return (
    <main className="platform-dashboard">
      <header className="platform-hero">
        <div>
          <p className="platform-eyebrow">Centro de control</p>
          <h1>Administración de plataforma</h1>
          <p>Gestiona clientes, cuentas de dueños y parqueaderos registrados en Dash Parking.</p>
        </div>
        <div className="platform-hero-actions">
          <Button type="button" variant="ghost" onClick={handleHome}>Ir al inicio</Button>
          <Button type="button" variant="secondary" onClick={handleLogout}>Cerrar sesión</Button>
        </div>
      </header>

      <section className="platform-stats" aria-label="Resumen de la plataforma">
        <Card className="platform-stat">
          <span>Dueños registrados</span>
          <strong>{owners.length}</strong>
          <small>{activeOwners} cuentas activas</small>
        </Card>
        <Card className="platform-stat">
          <span>Parqueaderos registrados</span>
          <strong>{parkingLots.length}</strong>
          <small>{activeLots} visibles para clientes</small>
        </Card>
        <Card className="platform-stat">
          <span>Clientes registrados</span>
          <strong>{clients.length}</strong>
          <small>{activeClients} cuentas activas</small>
        </Card>
        <Card className="platform-stat platform-stat--accent">
          <span>Parqueaderos inactivos</span>
          <strong>{parkingLots.length - activeLots}</strong>
          <small>Se pueden activar desde el listado</small>
        </Card>
      </section>

      <div className="platform-toolbar">
        <div className="platform-tabs" role="tablist" aria-label="Administrar">
          <button
            type="button"
            role="tab"
            aria-selected={section === "owners"}
            aria-controls="platform-management-panel"
            id="platform-owners-tab"
            className={section === "owners" ? "is-selected" : ""}
            onClick={() => { setSection("owners"); setSearch(""); }}
          >
            Dueños <span>{owners.length}</span>
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={section === "parkingLots"}
            aria-controls="platform-management-panel"
            id="platform-parking-lots-tab"
            className={section === "parkingLots" ? "is-selected" : ""}
            onClick={() => { setSection("parkingLots"); setSearch(""); }}
          >
            Parqueaderos <span>{parkingLots.length}</span>
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={section === "clients"}
            aria-controls="platform-management-panel"
            id="platform-clients-tab"
            className={section === "clients" ? "is-selected" : ""}
            onClick={() => { setSection("clients"); setSearch(""); }}
          >
            Usuarios <span>{clients.length}</span>
          </button>
        </div>
        <label className="platform-search">
          <span className="visually-hidden">Buscar en el listado</span>
          <input
            type="search"
            placeholder={
              section === "owners"
                ? "Buscar dueño o correo"
                : section === "parkingLots"
                  ? "Buscar parqueadero, titular o dirección"
                  : "Buscar cliente, correo o documento"
            }
            value={search}
            onChange={(event) => setSearch(event.target.value)}
          />
        </label>
      </div>

      {loadError && (
        <div className="platform-message platform-message--error" role="alert">
          <span>No se pudo cargar la información: {loadError}</span>
          <Button type="button" variant="ghost" onClick={() => void loadData()}>Reintentar</Button>
        </div>
      )}
      {actionError && <div className="platform-message platform-message--error" role="alert">{actionError}</div>}
      {notice && <div className="platform-message platform-message--success" role="status">{notice}</div>}

      {section === "owners" ? (
        <section
          className="platform-section"
          id="platform-management-panel"
          role="tabpanel"
          aria-labelledby="platform-owners-tab"
        >
          <div className="platform-section-heading">
            <div>
              <h2>Cuentas de dueños</h2>
              <p>Edita sus datos y controla el acceso a la plataforma.</p>
            </div>
            <Button
              type="button"
              onClick={() => { setShowCreateForm((current) => !current); setCreated(null); }}
            >
              {showCreateForm ? "Cerrar formulario" : "Crear dueño"}
            </Button>
          </div>
          <p className="platform-info">
            Desactivar una cuenta bloquea el inicio de sesión del dueño. El estado de sus parqueaderos
            es independiente y se administra en la pestaña Parqueaderos.
          </p>
          {created && (
            <div className="platform-message platform-message--success platform-temp-password" role="status">
              <div>
                <strong>Cuenta creada para {created.user.email}</strong>
                <p>La contraseña temporal se muestra una sola vez. Entrégala por un canal seguro.</p>
              </div>
              <code>{created.temporary_password}</code>
            </div>
          )}
          {showCreateForm && (
            <Card className="platform-create-card">
              <form className="platform-edit-form" onSubmit={submit}>
                <h3>Crear cuenta de dueño</h3>
                <div className="platform-fields-grid">
                  <label>
                    Nombres
                    <input
                      autoComplete="given-name"
                      required
                      minLength={2}
                      maxLength={120}
                      value={name}
                      onChange={(event) => setName(event.target.value)}
                    />
                  </label>
                  <label>
                    Apellidos
                    <input
                      autoComplete="family-name"
                      required
                      minLength={2}
                      maxLength={120}
                      value={surname}
                      onChange={(event) => setSurname(event.target.value)}
                    />
                  </label>
                  <label className="platform-field-wide">
                    Correo electrónico
                    <input
                      autoComplete="email"
                      type="email"
                      required
                      value={email}
                      onChange={(event) => setEmail(event.target.value)}
                    />
                  </label>
                </div>
                <Button type="submit" loading={creating}>Crear cuenta</Button>
              </form>
            </Card>
          )}
          {loading ? (
            <p className="platform-loading">Cargando dueños…</p>
          ) : visibleOwners.length > 0 ? (
            <div className="platform-record-list">
              {visibleOwners.map((owner) => (
                <OwnerCard
                  key={owner.id}
                  owner={owner}
                  busy={busyKey === `owner:${owner.id}`}
                  onSave={saveOwner}
                  onToggle={toggleOwner}
                />
              ))}
            </div>
          ) : (
            <div className="empty-state">
              {owners.length === 0 ? "Aún no hay cuentas de dueños." : "No se encontraron dueños con esa búsqueda."}
            </div>
          )}
        </section>
      ) : section === "parkingLots" ? (
        <section
          className="platform-section"
          id="platform-management-panel"
          role="tabpanel"
          aria-labelledby="platform-parking-lots-tab"
        >
          <div className="platform-section-heading">
            <div>
              <h2>Parqueaderos</h2>
              <p>Corrige sus datos generales y controla si aparecen para los clientes.</p>
            </div>
          </div>
          <p className="platform-info">
            Un parqueadero inactivo deja de aparecer en disponibilidad y no acepta reservas nuevas.
            No se elimina información ni se modifica automáticamente el acceso de su dueño.
          </p>
          {loading ? (
            <p className="platform-loading">Cargando parqueaderos…</p>
          ) : visibleLots.length > 0 ? (
            <div className="platform-record-list">
              {visibleLots.map((lot) => (
                <ParkingLotCard
                  key={lot.id}
                  lot={lot}
                  busy={busyKey === `lot:${lot.id}`}
                  onSave={saveParkingLot}
                  onToggle={toggleParkingLot}
                />
              ))}
            </div>
          ) : (
            <div className="empty-state">
              {parkingLots.length === 0
                ? "Aún no hay parqueaderos registrados."
                : "No se encontraron parqueaderos con esa búsqueda."}
            </div>
          )}
        </section>
      ) : (
        <section
          className="platform-section"
          id="platform-management-panel"
          role="tabpanel"
          aria-labelledby="platform-clients-tab"
        >
          <div className="platform-section-heading">
            <div>
              <h2>Usuarios registrados</h2>
              <p>Consulta, actualiza o desactiva cuentas de clientes registradas públicamente.</p>
            </div>
          </div>
          <p className="platform-info">
            Desactivar una cuenta bloquea el inicio de sesión, pero conserva sus vehículos, reservas
            e historial. Puedes reactivarla después; esta acción no elimina datos permanentemente.
          </p>
          {loading ? (
            <p className="platform-loading">Cargando usuarios…</p>
          ) : visibleClients.length > 0 ? (
            <div className="platform-record-list">
              {visibleClients.map((registeredClient) => (
                <ClientCard
                  key={registeredClient.id}
                  client={registeredClient}
                  busy={busyKey === `client:${registeredClient.id}`}
                  onSave={saveClient}
                  onToggle={toggleClient}
                />
              ))}
            </div>
          ) : (
            <div className="empty-state">
              {clients.length === 0
                ? "Aún no hay clientes registrados."
                : "No se encontraron clientes con esa búsqueda."}
            </div>
          )}
        </section>
      )}
    </main>
  );
}

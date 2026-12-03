import "./Footer.css";

export function Footer() {
  return (
    <footer className="app-footer">
      <span>Dash Parking</span>
      <span>Copyright © {new Date().getFullYear()}</span>
      <span>Todos los derechos reservados</span>
    </footer>
  );
}

import { Link, NavLink } from 'react-router-dom'
import Logo from './Logo'

export default function NavBar() {
  return (
    <header className="nav">
      <Link className="brand" to="/dashboard" aria-label="Mathlytic dashboard"><Logo size={30} /></Link>
      <nav className="nav-links">
        <NavLink to="/dashboard">Dashboard</NavLink>
        <NavLink to="/topics">Practice</NavLink>
        <NavLink to="/ask">Own question</NavLink>
        <NavLink to="/history">History</NavLink>
        <NavLink to="/account">Account</NavLink>
        <Link to="/logout">Log out</Link>
      </nav>
    </header>
  )
}

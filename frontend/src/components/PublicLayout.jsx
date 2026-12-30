import { Link } from 'react-router-dom'
import Logo from './Logo'

export default function PublicLayout({ children }) {
  return (
    <div className="public">
      <header className="public-head">
        <Link className="brand" to="/" aria-label="Mathlytic home"><Logo size={30} /></Link>
      </header>
      {children}
    </div>
  )
}

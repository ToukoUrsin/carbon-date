import { useEffect, useState } from 'react'
import Home from './Home'
import ReportPage from './ReportPage'
import Method from './Method'
import Profile from './Profile'
import { go } from './lib'

function useRoute() {
  const [p, setP] = useState(location.pathname + location.search)
  useEffect(() => { const f = () => setP(location.pathname + location.search); addEventListener('popstate', f); return () => removeEventListener('popstate', f) }, [])
  return p
}
function Link({ to, children, className }: { to: string; children: React.ReactNode; className?: string }) {
  return <a href={to} className={className} onClick={e => { if (e.metaKey || e.ctrlKey) return; e.preventDefault(); go(to) }}>{children}</a>
}
export { Link }

export default function App() {
  const route = useRoute()
  const path = route.split('?')[0]
  let page: React.ReactNode
  const m = path.match(/^\/(?:r|github\.com)\/([^/]+)\/([^/]+)\/?$/)
  if (m) page = <ReportPage owner={m[1]} name={m[2]} candidate={route.includes('view=candidate')} />
  else if (/^\/(?:u|github\.com)\/[A-Za-z0-9-]+\/?$/.test(path)) page = <Profile user={path.split('/')[2]} />
  else if (path === '/method') page = <Method />
  else page = <Home />
  return (
    <>
      <header className="top">
        <div className="wrap top-in">
          <Link to="/" className="brand"><span className="brand-mark" aria-hidden="true"><i /><i /><i /><b /></span>Carbon Date</Link>
          <nav aria-label="Main">
            <Link to="/">Check a repository</Link>
            <Link to="/method">How it works and error rates</Link>
          </nav>
        </div>
      </header>
      <main>{page}</main>
      <footer className="foot">
        <div className="wrap foot-in">
          <span>Carbon Date reads only public repositories and public package registries. It keeps commit hashes, nothing about people.</span>
          <span>Made by Touko Ursin · <a href="https://github.com/ToukoUrsin/carbon-date">Source code</a> · <a href="/method">Method and error rates</a></span>
        </div>
      </footer>
    </>
  )
}

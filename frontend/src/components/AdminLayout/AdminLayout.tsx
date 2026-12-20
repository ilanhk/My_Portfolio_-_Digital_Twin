import { NavLink, Outlet } from 'react-router-dom'
import styles from './AdminLayout.module.css'

const links = [
  { to: '/admin', label: 'Dashboard' },
  { to: '/admin/user-management', label: 'Users' },
  { to: '/admin/visitor-management', label: 'Visitors' },
  { to: '/admin/chat-viewer', label: 'Chats' },
  { to: '/admin/unknown-questions', label: 'Unknown questions' },
  { to: '/admin/project-management', label: 'Projects' },
]

export default function AdminLayout() {
  return (
    <div className={styles.layout}>
      <nav className={styles.sidebar} aria-label="Admin navigation">
        {links.map(({ to, label }) => (
          <NavLink
            key={to}
            to={to}
            end
            className={({ isActive }) => isActive ? `${styles.link} ${styles.active}` : styles.link}
          >
            {label}
          </NavLink>
        ))}
      </nav>
      <main className={styles.content}>
        <Outlet />
      </main>
    </div>
  )
}

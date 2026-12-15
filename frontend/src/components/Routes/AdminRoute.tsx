import { Navigate, Outlet } from 'react-router-dom'
import { useSelectAuth, useSelectIsAuthenticated } from '../../features/auth/state/authHooks'
import { SessionCheck } from './PrivateRoute'

const AdminRoute = () => {
  const user = useSelectAuth()
  const isAuthenticated = useSelectIsAuthenticated()

  if (!isAuthenticated || !user) return <SessionCheck />
  return user.role === 'owner' ? <Outlet /> : <Navigate to="/login" replace />
}

export default AdminRoute

import { useEffect, useState } from 'react'
import { useDispatch } from 'react-redux'
import { Navigate, Outlet } from 'react-router-dom'
import type { AppDispatch } from '../../app/store'
import { useSelectIsAuthenticated } from '../../features/auth/state/authHooks'
import { getCurrentUser } from '../../features/auth/state/authSlice'

export const SessionCheck = () => {
  const dispatch = useDispatch<AppDispatch>()
  const [sessionStatus, setSessionStatus] = useState<'checking' | 'unauthenticated' | 'error'>('checking')
  const [retry, setRetry] = useState(0)

  useEffect(() => {
    let active = true
    const request = dispatch(getCurrentUser())
    request.then((action) => {
      if (!active || getCurrentUser.fulfilled.match(action)) return
      setSessionStatus(action.payload === 'unauthenticated' ? 'unauthenticated' : 'error')
    })

    return () => {
      active = false
      request.abort()
    }
  }, [dispatch, retry])

  if (sessionStatus === 'checking') return <p>Checking your session...</p>
  if (sessionStatus === 'error') {
    return (
      <div role="alert">
        <p>Unable to check your session.</p>
        <button type="button" onClick={() => {
          setSessionStatus('checking')
          setRetry((count) => count + 1)
        }}>
          Retry
        </button>
      </div>
    )
  }
  return <Navigate to="/login" replace />
}

const PrivateRoute = () => {
  const isAuthenticated = useSelectIsAuthenticated()
  return isAuthenticated ? <Outlet /> : <SessionCheck />
}

export default PrivateRoute

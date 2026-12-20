import { useCallback } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import type { AppDispatch } from '../../../app/store'
import {
  forgotPassword,
  getCurrentUser,
  login,
  logout,
  register,
  resendVerification,
  resend2FA,
  clearLoginChallenge,
  resetPassword,
  verify2FA,
  verifyEmail,
} from './authSlice'
import type { RegisterRequest } from './authSlice'
import {
  selectAuth,
  selectAuthChallenge,
  selectAuthError,
  selectAuthMessage,
  selectAuthStatus,
  selectIsAuthenticated,
} from './authSelectors'

export const useSelectAuth = () => useSelector(selectAuth)
export const useSelectAuthStatus = () => useSelector(selectAuthStatus)
export const useSelectIsAuthenticated = () => useSelector(selectIsAuthenticated)
export const useSelectAuthChallenge = () => useSelector(selectAuthChallenge)
export const useSelectAuthError = () => useSelector(selectAuthError)
export const useSelectAuthMessage = () => useSelector(selectAuthMessage)

export const useLogin = () => {
  const dispatch = useDispatch<AppDispatch>()
  return useCallback(
    (email: string, password: string) => dispatch(login({ email, password })),
    [dispatch],
  )
}

export const useRegister = () => {
  const dispatch = useDispatch<AppDispatch>()
  return useCallback((body: RegisterRequest) => dispatch(register(body)), [dispatch])
}

export const useVerifyEmail = () => {
  const dispatch = useDispatch<AppDispatch>()
  return useCallback((token: string) => dispatch(verifyEmail(token)), [dispatch])
}

export const useVerify2FA = () => {
  const dispatch = useDispatch<AppDispatch>()
  return useCallback(
    (challenge: string, code: string) => dispatch(verify2FA({ challenge, code })),
    [dispatch],
  )
}

export const useResend2FA = () => {
  const dispatch = useDispatch<AppDispatch>()
  return useCallback((challenge: string) => dispatch(resend2FA(challenge)), [dispatch])
}

export const useClearLoginChallenge = () => {
  const dispatch = useDispatch<AppDispatch>()
  return useCallback(() => dispatch(clearLoginChallenge()), [dispatch])
}

export const useGetCurrentUser = () => {
  const dispatch = useDispatch<AppDispatch>()
  return useCallback(() => dispatch(getCurrentUser()), [dispatch])
}

export const useLogout = () => {
  const dispatch = useDispatch<AppDispatch>()
  return useCallback(() => dispatch(logout()), [dispatch])
}

export const useResendVerification = () => {
  const dispatch = useDispatch<AppDispatch>()
  return useCallback((email: string) => dispatch(resendVerification(email)), [dispatch])
}

export const useResetPassword = () => {
  const dispatch = useDispatch<AppDispatch>()
  return useCallback(
    (token: string, password: string) => dispatch(resetPassword({ token, password })),
    [dispatch],
  )
}

export const useForgotPassword = () => {
  const dispatch = useDispatch<AppDispatch>()
  return useCallback((email: string) => dispatch(forgotPassword(email)), [dispatch])
}

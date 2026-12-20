import { createAsyncThunk, createSlice, isAnyOf } from '@reduxjs/toolkit'
import type { PayloadAction } from '@reduxjs/toolkit'
import type { RootState } from '../../../app/store'
import { HttpError, post, request } from '../../../app/api'

export type User = {
  id: number
  email: string
  full_name: string
  company: string | null
  job_title: string | null
  hiring_for: string | null
  notes: string | null
  role: string | null
}

export type RegisterRequest = {
  email: string
  full_name: string
  password: string
  company?: string | null
  job_title?: string | null
  hiring_for?: string | null
  notes?: string | null
}

type MessageResponse = { message: string }
type LoginResponse = MessageResponse & { challenge: string }
type RequestStatus = 'idle' | 'loading' | 'succeeded' | 'failed'

export type AuthState = {
  user: User | null
  isAuthenticated: boolean
  challenge: string | null
  status: RequestStatus
  error: string | null
  message: string | null
}

const initialState: AuthState = {
  user: null,
  isAuthenticated: false,
  challenge: null,
  status: 'idle',
  error: null,
  message: null,
}

export const register = createAsyncThunk('auth/register', (body: RegisterRequest) =>
  post<User>('/auth/register', body),
)

export const verifyEmail = createAsyncThunk('auth/verifyEmail', (token: string) =>
  post<MessageResponse>('/auth/verify-email', { token }),
)

export const login = createAsyncThunk(
  'auth/login',
  (body: { email: string; password: string }) =>
    post<LoginResponse>('/auth/login', body),
)

export const verify2FA = createAsyncThunk(
  'auth/verify2FA',
  (body: { challenge: string; code: string }) =>
    post<MessageResponse>('/auth/verify-2fa', body),
)

export const resend2FA = createAsyncThunk('auth/resend2FA', (challenge: string) =>
  post<MessageResponse>('/auth/resend-2fa', { challenge }),
)

export const getCurrentUser = createAsyncThunk<User, void, { rejectValue: 'unauthenticated' }>(
  'auth/getCurrentUser',
  async (_, { rejectWithValue }) => {
    try {
      return await request<User>('/users/me')
    } catch (error) {
      if (error instanceof HttpError && error.status === 401) {
        return rejectWithValue('unauthenticated')
      }
      throw error
    }
  },
)

export const logout = createAsyncThunk('auth/logout', () =>
  post<MessageResponse>('/auth/logout', {}),
)

export const forgotPassword = createAsyncThunk('auth/forgotPassword', (email: string) =>
  post<MessageResponse>('/auth/forgot-password', { email }),
)

export const resendVerification = createAsyncThunk('auth/resendVerification', (email: string) =>
  post<MessageResponse>('/auth/resend-verification', { email }),
)

export const resetPassword = createAsyncThunk(
  'auth/resetPassword',
  (body: { token: string; password: string }) =>
    post<MessageResponse>('/auth/reset-password', body),
)

const authSlice = createSlice({
  name: 'auth',
  initialState,
  reducers: {
    clearLoginChallenge: (state) => {
      state.challenge = null
    },
    setCurrentUser: (state, action: PayloadAction<User>) => {
      state.user = action.payload
      state.isAuthenticated = true
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(register.fulfilled, (state) => {
        state.message = 'Registration successful. Please verify your email.'
      })
      .addCase(login.fulfilled, (state, action) => {
        state.challenge = action.payload.challenge
        state.message = action.payload.message
      })
      .addCase(login.pending, (state) => {
        state.challenge = null
      })
      .addCase(verify2FA.fulfilled, (state, action) => {
        state.isAuthenticated = true
        state.user = null
        state.challenge = null
        state.message = action.payload.message
      })
      .addCase(getCurrentUser.fulfilled, (state, action) => {
        state.user = action.payload
        state.isAuthenticated = true
      })
      .addCase(getCurrentUser.rejected, (state, action) => {
        if (action.payload === 'unauthenticated') {
          state.user = null
          state.isAuthenticated = false
        }
      })
      .addCase(logout.fulfilled, (state, action) => {
        state.user = null
        state.isAuthenticated = false
        state.challenge = null
        state.message = action.payload.message
      })
      .addMatcher(isAnyOf(verifyEmail.fulfilled, forgotPassword.fulfilled, resetPassword.fulfilled), (state, action) => {
        state.message = action.payload.message
      })
      .addMatcher(
        isAnyOf(register.pending, verifyEmail.pending, login.pending, verify2FA.pending, getCurrentUser.pending, logout.pending, forgotPassword.pending, resetPassword.pending),
        (state) => {
          state.status = 'loading'
          state.error = null
          state.message = null
        },
      )
      .addMatcher(
        isAnyOf(register.fulfilled, verifyEmail.fulfilled, login.fulfilled, verify2FA.fulfilled, getCurrentUser.fulfilled,         logout.fulfilled, forgotPassword.fulfilled, resetPassword.fulfilled),
        (state) => {
          state.status = 'succeeded'
        },
      )
      .addMatcher(
        isAnyOf(register.rejected, verifyEmail.rejected, login.rejected, verify2FA.rejected, getCurrentUser.rejected, logout.rejected, forgotPassword.rejected, resetPassword.rejected),
        (state, action) => {
          state.status = 'failed'
          state.error = action.payload === 'unauthenticated'
            ? 'Not authenticated'
            : action.error.message ?? 'Request failed'
        },
      )
  },
})

export const authState = (state: RootState) => state.authReducer

export const { clearLoginChallenge, setCurrentUser } = authSlice.actions
export default authSlice.reducer

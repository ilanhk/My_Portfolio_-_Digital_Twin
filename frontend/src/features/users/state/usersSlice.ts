import { createAsyncThunk, createSlice, isAnyOf } from '@reduxjs/toolkit'
import { request, write } from '../../../app/api'
import { pageQuery } from '../../../app/pagination'
import type { SearchPage } from '../../../app/pagination'
import type { RootState } from '../../../app/store'
import type { DataPoint, Range } from '../../../components/TimeSeriesBarChart/TimeSeriesBarChart'
import { getCurrentUser, logout, setCurrentUser, verify2FA } from '../../auth/state/authSlice'
import type { User } from '../../auth/state/authSlice'

export type UserUpdate = Partial<Pick<User, 'full_name' | 'email' | 'company' | 'job_title' | 'hiring_for' | 'notes'>> & {
  current_password?: string
}

export type UserPage = SearchPage

export const getUsers = createAsyncThunk('users/list', (page: UserPage = {}) =>
  request<User[]>(`/users/${pageQuery(page)}`),
)
export const getUser = createAsyncThunk('users/get', (id: number) => request<User>(`/users/${id}`))
export const loadUserStats = createAsyncThunk('users/loadStats', (range: Range) =>
  request<DataPoint[]>(`/users/analytics?range=${range}`),
)
export const updateUser = createAsyncThunk<User, { id: number; body: UserUpdate }, { state: RootState }>(
  'users/update',
  async ({ id, body }, { dispatch, getState }) => {
    const user = await write<User>(`/users/${id}`, 'PUT', body)
    const auth = getState().authReducer
    if (auth.isAuthenticated && auth.user?.id === user.id) dispatch(setCurrentUser(user))
    return user
  },
)
export const deleteUser = createAsyncThunk('users/delete', async (id: number) => {
  await write<{ message: string }>(`/users/${id}`, 'DELETE')
  return id
})

type UsersState = {
  items: User[]
  selected: User | null
  status: 'idle' | 'loading' | 'succeeded' | 'failed'
  error: string | null
  activeRequests: Record<string, true>
  revision: number
  listRequest: { id: string; revision: number } | null
  stats: DataPoint[]
  statsStatus: 'idle' | 'loading' | 'succeeded' | 'failed'
  statsError: string | null
  statsRequestId: string | null
}
const initialState: UsersState = {
  items: [], selected: null, status: 'idle', error: null, activeRequests: {}, revision: 0, listRequest: null,
  stats: [], statsStatus: 'idle', statsError: null, statsRequestId: null,
}

const usersSlice = createSlice({
  name: 'users',
  initialState,
  reducers: {},
  extraReducers: (builder) => {
    builder
      .addCase(getUsers.pending, (state, action) => {
        state.listRequest = { id: action.meta.requestId, revision: state.revision }
      })
      .addCase(getUsers.fulfilled, (state, action) => {
        if (!state.activeRequests[action.meta.requestId]) return
        if (state.listRequest?.id !== action.meta.requestId || state.listRequest.revision !== state.revision) return
        state.items = action.payload
      })
      .addCase(getUser.fulfilled, (state, action) => {
        if (state.activeRequests[action.meta.requestId]) state.selected = action.payload
      })
      .addCase(updateUser.fulfilled, (state, action) => {
        if (!state.activeRequests[action.meta.requestId]) return
        state.items = state.items.map((user) => user.id === action.payload.id ? action.payload : user)
        if (state.selected?.id === action.payload.id) state.selected = action.payload
        state.revision++
      })
      .addCase(deleteUser.fulfilled, (state, action) => {
        if (!state.activeRequests[action.meta.requestId]) return
        state.items = state.items.filter((user) => user.id !== action.payload)
        if (state.selected?.id === action.payload) state.selected = null
        state.revision++
      })
      .addCase(loadUserStats.pending, (state, action) => {
        state.stats = []
        state.statsStatus = 'loading'
        state.statsError = null
        state.statsRequestId = action.meta.requestId
      })
      .addCase(loadUserStats.fulfilled, (state, action) => {
        if (state.statsRequestId !== action.meta.requestId) return
        state.stats = action.payload
        state.statsStatus = 'succeeded'
        state.statsRequestId = null
      })
      .addCase(loadUserStats.rejected, (state, action) => {
        if (state.statsRequestId !== action.meta.requestId) return
        state.statsStatus = 'failed'
        state.statsError = action.error.message ?? 'Could not load user statistics'
        state.statsRequestId = null
      })
      .addCase(getCurrentUser.rejected, (_, action) => {
        if (action.payload === 'unauthenticated') return initialState
      })
      .addMatcher(isAnyOf(logout.fulfilled, verify2FA.fulfilled), () => initialState)
      .addMatcher(isAnyOf(getUsers.pending, getUser.pending, updateUser.pending, deleteUser.pending), (state, action) => {
        state.activeRequests[action.meta.requestId] = true
        state.status = 'loading'
        state.error = null
      })
      .addMatcher(isAnyOf(getUsers.fulfilled, getUser.fulfilled, updateUser.fulfilled, deleteUser.fulfilled), (state, action) => {
        if (!state.activeRequests[action.meta.requestId]) return
        delete state.activeRequests[action.meta.requestId]
        state.status = Object.keys(state.activeRequests).length ? 'loading' : state.error ? 'failed' : 'succeeded'
      })
      .addMatcher(isAnyOf(getUsers.rejected, getUser.rejected, updateUser.rejected, deleteUser.rejected), (state, action) => {
        if (!state.activeRequests[action.meta.requestId]) return
        delete state.activeRequests[action.meta.requestId]
        state.error = action.error.message ?? 'Request failed'
        state.status = Object.keys(state.activeRequests).length ? 'loading' : 'failed'
      })
  },
})

export const usersState = (state: RootState) => state.usersReducer
export default usersSlice.reducer

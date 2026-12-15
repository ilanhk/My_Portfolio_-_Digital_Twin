import { createAsyncThunk, createSlice, isAnyOf } from '@reduxjs/toolkit'
import { deleteNoContent, request, write } from '../../../app/api'
import type { RootState } from '../../../app/store'
import { getCurrentUser, logout, verify2FA } from '../../auth/state/authSlice'

export type Visitor = {
  id: number
  full_name: string
  email: string
  phone_number: string | null
  company: string | null
  job_title: string | null
  hiring_for: string | null
  job_description: string | null
  notes: string | null
  created_at: string
  updated_at: string
}

export type VisitorUpdate = Partial<Pick<Visitor, 'full_name' | 'email' | 'phone_number' | 'company' | 'job_title' | 'hiring_for' | 'job_description' | 'notes'>>
export type VisitorPage = { limit?: number; offset?: number }

export const getVisitors = createAsyncThunk('visitors/list', (page: VisitorPage = {}) => {
  const query = new URLSearchParams()
  if (page.limit !== undefined) query.set('limit', String(page.limit))
  if (page.offset !== undefined) query.set('offset', String(page.offset))
  const suffix = query.toString()
  return request<Visitor[]>(`/visitors/${suffix ? `?${suffix}` : ''}`)
})
export const getVisitor = createAsyncThunk('visitors/get', (id: number) => request<Visitor>(`/visitors/${id}`))
export const updateVisitor = createAsyncThunk(
  'visitors/update',
  ({ id, body }: { id: number; body: VisitorUpdate }) =>
    write<{ message: string }>(`/visitors/${id}`, 'PUT', body),
)
export const deleteVisitor = createAsyncThunk('visitors/delete', async (id: number) => {
  await deleteNoContent(`/visitors/${id}`)
  return id
})

type VisitorsState = {
  items: Visitor[]
  selected: Visitor | null
  needsRefresh: boolean
  status: 'idle' | 'loading' | 'succeeded' | 'failed'
  error: string | null
  activeRequests: Record<string, true>
  revision: number
  listRequest: { id: string; revision: number } | null
}
const initialState: VisitorsState = {
  items: [], selected: null, needsRefresh: false, status: 'idle', error: null, activeRequests: {},
  revision: 0, listRequest: null,
}

const visitorsSlice = createSlice({
  name: 'visitors',
  initialState,
  reducers: {},
  extraReducers: (builder) => {
    builder
      .addCase(getVisitors.pending, (state, action) => {
        state.listRequest = { id: action.meta.requestId, revision: state.revision }
      })
      .addCase(getVisitors.fulfilled, (state, action) => {
        if (!state.activeRequests[action.meta.requestId]) return
        if (state.listRequest?.id !== action.meta.requestId || state.listRequest.revision !== state.revision) return
        state.items = action.payload
        state.needsRefresh = false
      })
      .addCase(getVisitor.fulfilled, (state, action) => {
        if (state.activeRequests[action.meta.requestId]) state.selected = action.payload
      })
      .addCase(updateVisitor.fulfilled, (state, action) => {
        if (!state.activeRequests[action.meta.requestId]) return
        if (state.selected?.id === action.meta.arg.id) state.selected = null
        state.needsRefresh = true
        state.revision++
      })
      .addCase(deleteVisitor.fulfilled, (state, action) => {
        if (!state.activeRequests[action.meta.requestId]) return
        state.items = state.items.filter((visitor) => visitor.id !== action.payload)
        if (state.selected?.id === action.payload) state.selected = null
        state.needsRefresh = true
        state.revision++
      })
      .addCase(getCurrentUser.rejected, (_, action) => {
        if (action.payload === 'unauthenticated') return initialState
      })
      .addMatcher(isAnyOf(logout.fulfilled, verify2FA.fulfilled), () => initialState)
      .addMatcher(isAnyOf(getVisitors.pending, getVisitor.pending, updateVisitor.pending, deleteVisitor.pending), (state, action) => {
        state.activeRequests[action.meta.requestId] = true
        state.status = 'loading'
        state.error = null
      })
      .addMatcher(isAnyOf(getVisitors.fulfilled, getVisitor.fulfilled, updateVisitor.fulfilled, deleteVisitor.fulfilled), (state, action) => {
        if (!state.activeRequests[action.meta.requestId]) return
        delete state.activeRequests[action.meta.requestId]
        state.status = Object.keys(state.activeRequests).length ? 'loading' : state.error ? 'failed' : 'succeeded'
      })
      .addMatcher(isAnyOf(getVisitors.rejected, getVisitor.rejected, updateVisitor.rejected, deleteVisitor.rejected), (state, action) => {
        if (!state.activeRequests[action.meta.requestId]) return
        delete state.activeRequests[action.meta.requestId]
        state.error = action.error.message ?? 'Request failed'
        state.status = Object.keys(state.activeRequests).length ? 'loading' : 'failed'
      })
  },
})

export const visitorsState = (state: RootState) => state.visitorsReducer
export default visitorsSlice.reducer

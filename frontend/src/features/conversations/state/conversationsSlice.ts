import { createAsyncThunk, createSlice, isAnyOf } from '@reduxjs/toolkit'
import { post, request } from '../../../app/api'
import { getCurrentUser, logout, verify2FA } from '../../auth/state/authSlice'
import type { DataPoint, Range } from '../../../components/TimeSeriesBarChart/TimeSeriesBarChart'
import type { RootState } from '../../../app/store'

export type Conversation = { id: number; title: string; title_generated: boolean; updated_at: string }
const pageSize = 50

export const loadConversations = createAsyncThunk(
  'conversations/load',
  (offset: number) => request<Conversation[]>(`/conversations/mine?limit=${pageSize}&offset=${offset}`),
)

export const generateConversationTitle = createAsyncThunk(
  'conversations/generateTitle',
  (id: number) => post<{ title: string }>(`/conversations/mine/${id}/title`, {}),
)

export const loadConversationStats = createAsyncThunk(
  'conversations/loadStats',
  (range: Range) => request<DataPoint[]>(`/conversations/analytics?range=${range}`),
)

type ConversationsState = {
  items: Conversation[]
  status: 'idle' | 'loading' | 'succeeded' | 'failed'
  error: string | null
  requestId: string | null
  hasMore: boolean
  titleErrors: Record<number, string>
  titleRequests: Record<number, string>
  stats: DataPoint[]
  statsStatus: 'idle' | 'loading' | 'succeeded' | 'failed'
  statsRequestId: string | null
}

const initialState: ConversationsState = {
  items: [], status: 'idle', error: null, requestId: null, hasMore: false,
  titleErrors: {}, titleRequests: {},
  stats: [], 
  statsStatus: 'idle', 
  statsRequestId: null,
}

const conversationsSlice = createSlice({
  name: 'conversations',
  initialState,
  reducers: {},
  extraReducers: (builder) => {
    builder
      .addCase(loadConversations.pending, (state, action) => {
        state.status = 'loading'
        state.error = null
        state.requestId = action.meta.requestId
      })
      .addCase(loadConversations.fulfilled, (state, action) => {
        if (state.requestId !== action.meta.requestId) return
        state.items = action.meta.arg === 0 ? action.payload : [
          ...state.items,
          ...action.payload.filter((item) => !state.items.some((existing) => existing.id === item.id)),
        ]
        state.hasMore = action.payload.length === pageSize
        state.status = 'succeeded'
        state.requestId = null
      })
      .addCase(loadConversations.rejected, (state, action) => {
        if (state.requestId !== action.meta.requestId) return
        state.status = 'failed'
        state.error = action.error.message ?? 'Could not load conversations'
        state.requestId = null
      })
      .addCase(generateConversationTitle.pending, (state, action) => {
        state.titleRequests[action.meta.arg] = action.meta.requestId
        delete state.titleErrors[action.meta.arg]
      })
      .addCase(generateConversationTitle.fulfilled, (state, action) => {
        if (state.titleRequests[action.meta.arg] !== action.meta.requestId) return
        delete state.titleRequests[action.meta.arg]
        const conversation = state.items.find((item) => item.id === action.meta.arg)
        if (conversation) {
          conversation.title = action.payload.title
          conversation.title_generated = true
        }
      })
      .addCase(generateConversationTitle.rejected, (state, action) => {
        if (state.titleRequests[action.meta.arg] !== action.meta.requestId) return
        delete state.titleRequests[action.meta.arg]
        state.titleErrors[action.meta.arg] = action.error.message ?? 'Could not generate title'
      })
      .addCase(getCurrentUser.rejected, (_, action) => {
        if (action.payload === 'unauthenticated') return initialState
      })
            .addCase(loadConversationStats.pending, (state, action) => {
        state.stats = []
        state.statsStatus = 'loading'
        state.statsRequestId = action.meta.requestId
      })
      .addCase(loadConversationStats.fulfilled, (state, action) => {
        if (state.statsRequestId !== action.meta.requestId) return
        state.stats = action.payload
        state.statsStatus = 'succeeded'
      })
      .addCase(loadConversationStats.rejected, (state, action) => {
        if (state.statsRequestId !== action.meta.requestId) return
        state.statsStatus = 'failed'
      })
      .addMatcher(isAnyOf(logout.fulfilled, verify2FA.fulfilled), () => initialState)
  },
})

export const conversationsState = (state: RootState) => state.conversationsReducer
export default conversationsSlice.reducer

import { createAsyncThunk, createSlice, isAnyOf } from '@reduxjs/toolkit'
import { deleteNoContent, request } from '../../../app/api'
import { pageQuery } from '../../../app/pagination'
import type { SearchPage } from '../../../app/pagination'
import type { RootState } from '../../../app/store'
import { getCurrentUser, logout, verify2FA } from '../../auth/state/authSlice'

export type UnknownQuestion = {
  id: number
  conversation_id: number
  question: string
  created_at: string
}

export type UnknownQuestionsPage = SearchPage

export const getUnknownQuestions = createAsyncThunk(
  'unknownQuestions/list',
  (page: UnknownQuestionsPage = {}) => {
    return request<UnknownQuestion[]>(`/unknown-questions/${pageQuery(page)}`)
  },
)

export const deleteUnknownQuestion = createAsyncThunk(
  'unknownQuestions/delete',
  async (id: number) => {
    await deleteNoContent(`/unknown-questions/${id}`)
    return id
  },
)

type UnknownQuestionsState = {
  items: UnknownQuestion[]
  status: 'idle' | 'loading' | 'succeeded' | 'failed'
  error: string | null
  needsRefresh: boolean
  activeRequests: Record<string, true>
  revision: number
  listRequest: { id: string; revision: number } | null
}

const initialState: UnknownQuestionsState = {
  items: [],
  status: 'idle',
  error: null,
  needsRefresh: false,
  activeRequests: {},
  revision: 0,
  listRequest: null,
}

const unknownQuestionsSlice = createSlice({
  name: 'unknownQuestions',
  initialState,
  reducers: {},
  extraReducers: (builder) => {
    builder
      .addCase(getUnknownQuestions.pending, (state, action) => {
        state.listRequest = { id: action.meta.requestId, revision: state.revision }
      })
      .addCase(getUnknownQuestions.fulfilled, (state, action) => {
        if (!state.activeRequests[action.meta.requestId]) return
        if (state.listRequest?.id !== action.meta.requestId || state.listRequest.revision !== state.revision) return
        state.items = action.payload
        state.needsRefresh = false
      })
      .addCase(deleteUnknownQuestion.fulfilled, (state, action) => {
        if (!state.activeRequests[action.meta.requestId]) return
        state.items = state.items.filter((question) => question.id !== action.payload)
        state.needsRefresh = true
        state.revision++
      })
      .addCase(getCurrentUser.rejected, (_, action) => {
        if (action.payload === 'unauthenticated') return initialState
      })
      .addMatcher(isAnyOf(logout.fulfilled, verify2FA.fulfilled), () => initialState)
      .addMatcher(isAnyOf(getUnknownQuestions.pending, deleteUnknownQuestion.pending), (state, action) => {
        state.activeRequests[action.meta.requestId] = true
        state.status = 'loading'
        state.error = null
      })
      .addMatcher(isAnyOf(getUnknownQuestions.fulfilled, deleteUnknownQuestion.fulfilled), (state, action) => {
        if (!state.activeRequests[action.meta.requestId]) return
        delete state.activeRequests[action.meta.requestId]
        state.status = Object.keys(state.activeRequests).length ? 'loading' : state.error ? 'failed' : 'succeeded'
      })
      .addMatcher(isAnyOf(getUnknownQuestions.rejected, deleteUnknownQuestion.rejected), (state, action) => {
        if (!state.activeRequests[action.meta.requestId]) return
        delete state.activeRequests[action.meta.requestId]
        if (deleteUnknownQuestion.rejected.match(action) || state.listRequest?.id === action.meta.requestId) {
          state.error = action.error.message ?? 'Request failed'
        }
        state.status = Object.keys(state.activeRequests).length ? 'loading' : state.error ? 'failed' : 'succeeded'
      })
  },
})

export const unknownQuestionsState = (state: RootState) => state.unknownQuestionsReducer
export default unknownQuestionsSlice.reducer

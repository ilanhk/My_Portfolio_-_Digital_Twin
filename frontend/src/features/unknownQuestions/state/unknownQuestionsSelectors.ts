import { createSelector } from '@reduxjs/toolkit'
import { unknownQuestionsState } from './unknownQuestionsSlice'

export const selectUnknownQuestions = createSelector([unknownQuestionsState], (state) => state.items)
export const selectUnknownQuestionsStatus = createSelector([unknownQuestionsState], (state) => state.status)
export const selectUnknownQuestionsError = createSelector([unknownQuestionsState], (state) => state.error)
export const selectUnknownQuestionsNeedRefresh = createSelector([unknownQuestionsState], (state) => state.needsRefresh)
